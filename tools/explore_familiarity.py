"""Rebuild or audit the frozen Explore familiarity signals from local exports."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import re
from zipfile import ZipFile

from engine import estimates, familiarity
from engine.catalog import build_catalog, normalize
from engine.match import AnswerMatcher

GEO = Path(__file__).resolve().parents[1] / "docs/planning/global-geography"


def fetch(args, catalog):
    """Refresh from WDQS, sequentially, keeping batches resumable for this input set."""
    from urllib.parse import urlencode
    from urllib.request import Request, urlopen
    from tools.india_source_collect import ENTITY_URI, USER_AGENT, WD

    ids = set()
    with (args.beta / "bulk-evidence.jsonl").open(encoding="utf8") as stream:
        for line in stream:
            ids.add(json.loads(line)["record"])
    for question in catalog["questions"]:
        for answer in question["answers"]:
            match = re.search(r"-(q[0-9]+)$", answer["id"])
            if match:
                ids.add(match[1].upper())
    for source in catalog["sources"].values():
        if source["url"].startswith("https://www.wikidata.org/wiki/"):
            ids.add(source["url"].split("/")[-1])
    for path in GEO.glob("*-*.json"):
        for row in json.loads(path.read_text(encoding="utf8")).get("rows", []):
            ids.add(row[-1])
    ids = sorted(i for i in ids if re.fullmatch("Q[1-9][0-9]*", i))
    if not ids:
        raise ValueError("Empty QID list")
    folder = args.sitelinks
    folder.mkdir(parents=True, exist_ok=True)
    pin = folder / "input.sha256"
    digest = hashlib.sha256("\n".join(ids).encode()).hexdigest()
    if any(folder.iterdir()) and (not pin.exists() or pin.read_text() != digest):
        raise ValueError("Choose a fresh --sitelinks directory for a new input set")
    pin.write_text(digest, encoding="ascii")
    for start in range(0, len(ids), 5000):
        path = folder / f"{start}.csv"
        if path.exists():
            continue
        batch = set(ids[start:start + 5000])
        values = " ".join("wd:" + i for i in sorted(batch))
        query = "SELECT ?item ?links WHERE { VALUES ?item { " + values + " } ?item wikibase:sitelinks ?links. }"
        request = Request(WD, data=urlencode({"query": query}).encode(),
                          headers={"User-Agent": USER_AGENT, "Accept": "text/csv"})
        with urlopen(request, timeout=90) as response:
            raw = response.read()
        rows = list(csv.reader(io.StringIO(raw.decode())))
        if len(rows) < 2 or rows[0] != ["item", "links"]:
            raise ValueError("Invalid Wikidata response")
        for uri, count in rows[1:]:
            match = ENTITY_URI.fullmatch(uri)
            if not match or match[1] not in batch or not count.isdigit():
                raise ValueError("Unexpected Wikidata row")
            batch.remove(match[1])
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(raw)
        tmp.replace(path)
    (folder / "complete").write_text(digest, encoding="ascii")


def population(directory):
    sources = json.loads((GEO / "manifest.json").read_text(encoding="utf8"))["sources"]
    result = {}
    for name, key, value in [("cities15000.zip", 0, 14), ("countryInfo.txt", 16, 7)]:
        raw = (directory / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != sources[name]["sha256"]:
            raise ValueError(f"GeoNames snapshot mismatch for {name}")
        if name.endswith(".zip"):
            with ZipFile(io.BytesIO(raw)) as archive:
                raw = archive.read("cities15000.txt")
        for line in raw.decode().splitlines():
            if line and not line.startswith("#"):
                row = line.split("\t")
                if row[value].isdigit() and int(row[value]):
                    result[row[key]] = int(row[value])
    return result


def build(args, catalog):
    if (args.sitelinks / "input.sha256").exists() and not (args.sitelinks / "complete").exists():
        raise ValueError("Incomplete sitelink collection")
    links = {}
    for path in sorted(args.sitelinks.glob("[0-9]*.csv")):
        with path.open(encoding="utf8", newline="") as stream:
            for row in csv.DictReader(stream):
                qid = row["item"].split("/")[-1]
                count = int(row["links"])
                if not re.fullmatch("Q[1-9][0-9]*", qid) or count < 0 or qid in links:
                    raise ValueError(f"Invalid or repeated sitelink record {qid}")
                links[qid] = count
    if not links:
        raise ValueError("Missing Wikidata exports")
    people = population(args.geonames)
    geo = {}
    for path in GEO.glob("*-*.json"):
        key = "global-geo-" + path.stem.rsplit("-", 1)[0]
        for row in json.loads(path.read_text(encoding="utf8")).get("rows", []):
            geo[key, normalize(row[1])] = row[-1]
    evidence = defaultdict(set)
    with (args.beta / "bulk-evidence.jsonl").open(encoding="utf8") as stream:
        for line in stream:
            row = json.loads(line)
            evidence[row["answer_id"]].add(row["record"])
    records = {}
    for q in catalog["questions"]:
        key = q["id"]
        if estimates._load().get(key, {}).get("question_version") == q["version"]:
            continue
        values = []
        kinds = set()
        for a in q["answers"]:
            aid = a["id"]
            ids = evidence.get(aid, set()).copy()
            match = re.search(r"-(q[0-9]+)$", aid)
            if match:
                ids.add(match[1].upper())
            feature = geo.get((key, normalize(a["name"])), "")
            ids.add(feature)
            places = {feature} if feature.isdigit() else set()
            for ref in a["source_ids"]:
                url = catalog["sources"][ref]["url"]
                if url.startswith("https://www.wikidata.org/wiki/"):
                    ids.add(url.split("/")[-1])
                if url.startswith("https://www.geonames.org/"):
                    places.add(url.split("/")[3])
            signal = max((people[p] for p in places if p in people), default=None)
            if signal is not None:
                kinds.add("population")
            else:
                signal = max((links[i] for i in ids if i in links), default=None)
                if signal is not None:
                    kinds.add("sitelinks")
            values.append(signal)
        if len(kinds) > 1:
            raise ValueError(f"Incompatible units in {key}")
        records[key] = dict(digest=familiarity.fingerprint(q), kind=next(iter(kinds), "editorial"), values=values)
    for prefix in ("bulk", "global", "regional"):
        group = {k: v for k, v in records.items() if k.split("-")[0] == prefix or
                 (prefix == "regional" and not k.startswith(("bulk-", "global-")))}
        path = args.out / f"signals-{prefix}.json"
        lines = [json.dumps(k) + ":" + json.dumps(group[k], separators=(",", ":")) for k in sorted(group)]
        path.write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf8", newline="\n")


def audit(catalog):
    totals = Counter()
    edits = familiarity.overrides()
    seen = set()
    for q in catalog["questions"]:
        key = q["id"]
        tiers = estimates.for_question(q)
        if set(tiers) != {a["id"] for a in q["answers"]} or not set(tiers.values()) <= estimates.POINTS.keys():
            raise ValueError(f"Missing or invalid tiers for {key}")
        if isinstance(tiers, familiarity.ExploreTiers):
            seen.add(key)
            record = familiarity.snapshot()[key]
            if edits.get(key, {}).keys() - {a["name"] for a in q["answers"]}:
                raise ValueError(f"Stale edits for {key}")
            known = sum(v is not None for v in record["values"])
            totals[record["kind"]] += known
            totals["without_proxy"] += len(tiers) - known
            totals["overrides"] += len(edits.get(key, {}))
            totals["expanded"] += len(tiers)
            matcher = AnswerMatcher({"questions": [q]})
            reachable = set()
            for answer in q["answers"]:
                tier = tiers[answer["id"]]
                if tier in reachable:
                    continue
                result = matcher.validate(key, answer["name"])
                if result["status"] == "accepted" and result["answer"]["id"] == answer["id"]:
                    reachable.add(tier)
            if reachable != estimates.POINTS.keys():
                raise ValueError(f"Unreachable reward for {key}: {estimates.POINTS.keys() - reachable}")
            totals["five_tiers"] += 1
        totals["memberships"] += len(tiers)
    if seen != familiarity.snapshot().keys() or edits.keys() - seen:
        raise ValueError("Stale question in familiarity pack")
    print(json.dumps(dict(totals, expanded_questions=len(seen)), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["fetch", "build", "audit"])
    parser.add_argument("--beta", type=Path, default=Path("build/beta"))
    parser.add_argument("--sitelinks", type=Path, default=Path("build/sitelinks"))
    parser.add_argument("--geonames", type=Path, default=Path("build/global-geo-raw"))
    parser.add_argument("--out", type=Path, default=familiarity.ROOT)
    args = parser.parse_args()
    catalog = build_catalog(args.beta / "data")
    if args.action == "fetch":
        fetch(args, catalog)
    elif args.action == "build":
        args.out.mkdir(exist_ok=True, parents=True)
        build(args, catalog)
    else:
        audit(catalog)
