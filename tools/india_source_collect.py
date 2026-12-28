"""India dataset discovery: bounded, provenance-rich candidates, never live answers.

Run e.g. python -m tools.india_source_collect wikidata --recipe culture-heritage --out /tmp/drifted-heritage
or python -m tools.india_source_collect gi --pdf /path/to/GI.pdf --out /tmp/drifted-gi
Requires pdfplumber only for GI PDF extraction. Outputs are exclusive new directories.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import tempfile
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from engine.catalog import normalize

WD = "https://query.wikidata.org/sparql"
WB = "https://www.wikidata.org/w/api.php"
LANGS = ("en", "hi", "ta", "te", "kn", "ml", "bn", "mr", "gu", "pa", "or", "as", "ur")
MAX_BYTES = 8 * 1024 * 1024
QID = re.compile(r"Q[1-9][0-9]*\Z")
ENTITY_URI = re.compile(r"https?://www\.wikidata\.org/entity/(Q[1-9][0-9]*)\Z")
GI_SOURCE = "https://ipindia.gov.in/geographical-indications-track-application-list-of-registered-geographical-indications-and-authorised-users-part-a-register-list-of-registered-gi-of-india"
# Fixed, intentionally conservative discovery predicates. Presence in the
# results is not proof of question membership. A cap does not imply completeness.
RECIPES = {
    "culture-heritage": ("culture", "?item wdt:P17 wd:Q668; wdt:P1435 wd:Q9259.", "Indian World Heritage designation candidates; cultural category/component must be independently checked"),
    "culture-mosques": ("culture", "?item wdt:P17 wd:Q668; wdt:P31 wd:Q32815.", "Indian items explicitly typed as mosques; check building, age, and location"),
    "food-dishes": ("food", "?item wdt:P495 wd:Q668; wdt:P31 wd:Q746549.", "Dishes explicitly typed as dish and originating in India; incomplete by design"),
    "food-origin-expanded": ("food", "VALUES ?root { wd:Q746549 wd:Q2095 wd:Q40050 } ?item wdt:P495 wd:Q668; wdt:P31/wdt:P279* ?root.", "Broader Indian-origin food, dish and beverage candidates; verify type, scope and origin"),
    "geography-cities": ("geography", "?item wdt:P17 wd:Q668; wdt:P31 wd:Q515.", "Items explicitly typed as cities in India; administrative status needs reconciliation"),
    "cinema-films": ("cinema", "?item wdt:P495 wd:Q668; wdt:P31 wd:Q11424.", "Items explicitly typed as films originating in India; verify feature and language scope"),
    "music-singers": ("music", "?item wdt:P27 wd:Q668; wdt:P106 wd:Q177220.", "Indian citizenship and singer occupation; does not establish specific performance credits"),
    "sports-athletes": ("sports", "?item wdt:P27 wd:Q668; wdt:P106 wd:Q2066131.", "Indian citizenship and athlete occupation; verify event and representation"),
    "lifestyle-brands": ("lifestyle", "?item wdt:P495 wd:Q668; wdt:P31 wd:Q431289.", "Indian-origin brand candidates; check product scope, existence and aliases"),
}
USER_AGENT = "Drifted/0.1 (public factual candidate collection; https://github.com/Adiya-07/Drifted)"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def clean(value):
    return " ".join(str(value or "").split())


def get_json(endpoint, params):
    request = Request(endpoint + "?" + urlencode(params), headers={
        "User-Agent": USER_AGENT, "Accept": "application/json, application/sparql-results+json"})
    with urlopen(request, timeout=40) as response:
        if response.status != 200:
            raise ValueError(f"Unexpected source status {response.status}")
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Source response exceeded byte limit")
    return json.loads(raw), sha(raw)


def recipe_query(recipe, limit):
    if recipe not in RECIPES or type(limit) is not int or not 1 <= limit <= 500:
        raise ValueError("Choose a registered recipe and limit between 1 and 500")
    return f"SELECT DISTINCT ?item WHERE {{ {RECIPES[recipe][1]} }} ORDER BY ?item LIMIT {limit}"


def parse_ids(payload):
    bindings = payload.get("results", {}).get("bindings")
    if not isinstance(bindings, list):
        raise ValueError("Invalid SPARQL bindings")
    ids = []
    for binding in bindings:
        match = ENTITY_URI.fullmatch(binding.get("item", {}).get("value", ""))
        if not match:
            raise ValueError("Invalid Wikidata entity URI")
        ids.append(match.group(1))
    return sorted(set(ids), key=lambda q: int(q[1:]))


def entity_rows(payload, ids, recipe):
    entries = payload.get("entities", {})
    if not isinstance(entries, dict) or set(entries) != set(ids):
        raise ValueError("Entity response IDs do not match requested batch")
    theme, _, scope = RECIPES[recipe]
    rows, missing = [], []
    for qid in ids:
        e = entries[qid]
        if "missing" in e or not e.get("labels", {}).get("en", {}).get("value"):
            missing.append(qid)
            continue
        if e.get("id") != qid or not QID.fullmatch(qid):
            raise ValueError("Unexpected entity ID")
        labels, aliases = {}, {}
        for lang in LANGS:
            value = clean(e.get("labels", {}).get(lang, {}).get("value"))
            if value and normalize(value):
                labels[lang] = value
            alternatives = sorted({clean(a.get("value")) for a in e.get("aliases", {}).get(lang, [])
                                   if normalize(clean(a.get("value")))})
            if alternatives:
                aliases[lang] = alternatives
        # Only labels and alias facts, no copied article prose or images.
        rows.append({"entity_id": f"wd:{qid}", "theme": theme, "recipe": recipe,
                     "canonical": labels["en"], "labels": labels, "aliases": aliases,
                     "source_url": f"https://www.wikidata.org/wiki/{qid}", "source_license": "CC0",
                     "scope_hint": scope, "review_status": "candidate_unreviewed"})
    return rows, missing


def collision_summary(rows):
    index = defaultdict(set)
    for row in rows:
        labels = list(row["labels"].values()) + [s for values in row["aliases"].values() for s in values]
        for label in labels:
            if normalize(label):
                index[normalize(label)].add(row["entity_id"])
    return {"normalized_keys": len(index), "ambiguous_keys": sum(len(v) > 1 for v in index.values()),
            "language_label_counts": {lang: sum(lang in r["labels"] for r in rows) for lang in LANGS}}


def collect_wikidata(recipe, limit, fetch=get_json):
    query = recipe_query(recipe, limit)
    payload, digest = fetch(WD, {"query": query, "format": "json"})
    qids = parse_ids(payload)
    if len(qids) > limit:
        raise ValueError("Source exceeded requested entity limit")
    rows, missing, hashes = [], [], []
    for i in range(0, len(qids), 50):
        batch = qids[i:i+50]
        doc, h = fetch(WB, {"action": "wbgetentities", "ids": "|".join(batch),
                            "props": "labels|aliases", "languages": "|".join(LANGS), "format": "json"})
        part, lost = entity_rows(doc, batch, recipe)
        rows.extend(part)
        missing.extend(lost)
        hashes.append(h)
    return rows, {"recipe": recipe, "theme": RECIPES[recipe][0], "scope_hint": RECIPES[recipe][2],
                  "source": WD, "entity_endpoint": WB, "license": "CC0", "query": query,
                  "query_response_sha256": digest, "entity_response_sha256": hashes,
                  "returned_ids": len(qids), "exported_entities": len(rows), "missing_english_labels": missing,
                  "requested_limit": limit, "limit_reached": len(qids) == limit, "exhaustive": False,
                  **collision_summary(rows)}


def parse_gi_tables(pages, expected_count=None):
    """Rows from the specified IP India state-wise registration PDF format.

    Fail closed on an unexpected serial sequence; preserve wrapped cell text
    and stable application numbers. No inference that a GI product is a dish.
    """
    rows = []
    for page, tables in pages:
        for table in tables:
            for raw in table:
                if len(raw) != 7:
                    if any(clean(value) for value in raw):
                        raise ValueError(f"Unexpected GI table width on page {page}")
                    continue
                serial, app, name, status, date, goods, state = map(clean, raw)
                if not serial.isdigit():
                    if serial.lower().startswith("sl.") or not any((serial, app, name, status, date, goods, state)):
                        continue
                    raise ValueError(f"Unrecognized GI table row on page {page}: {serial}")
                app_ids = re.split(r"\s*[, &]\s*", app) if app else []
                app_ids = [a for a in app_ids if a]
                if (int(serial) != len(rows) + 1 or not app_ids or not all(a.isdigit() for a in app_ids) or not all((name, date, goods, state))
                        or status.casefold() != "registered"):
                    raise ValueError(f"Invalid/incomplete GI row {serial} on page {page}")
                rows.append({"source_record_id": "gi:" + "+".join(app_ids), "serial": int(serial),
                             "application_number": app, "application_numbers": app_ids,
                             "canonical": name, "goods": goods.casefold(), "state": state, "filing_date": date,
                             "source_url": GI_SOURCE, "locator": f"PDF page {page}, serial {serial}",
                             "source_license": "pending_resource_review", "review_status": "candidate_unreviewed"})
    if not rows or (expected_count is not None and len(rows) != expected_count):
        raise ValueError("GI extraction did not match expected count")
    return rows


def collect_gi(path, expected_count):
    import pdfplumber  # optional extraction dependency, local user-supplied PDF
    raw = path.read_bytes()
    with pdfplumber.open(path) as doc:
        rows = parse_gi_tables(((i, p.extract_tables()) for i, p in enumerate(doc.pages, 1)), expected_count)
    goods = Counter(r["goods"] for r in rows)
    apps = Counter(a for r in rows for a in r["application_numbers"])
    return rows, {"source": GI_SOURCE, "input_filename": path.name, "input_sha256": sha(raw),
                  "license": "pending_resource_review", "expected_count": expected_count,
                  "exported_records": len(rows), "goods": dict(sorted(goods.items())),
                  "duplicate_application_numbers": sorted(a for a, n in apps.items() if n > 1),
                  "note": "Every row remains a candidate. Do not redistribute raw extraction before resource-licence review."}


def write_pack(out, rows, report):
    # Use a temporary sibling and exclusive final directory; never touch a
    # catalog, a player database, or an already collected source pack.
    if out.exists():
        raise FileExistsError(f"Output already exists: {out}")
    if not out.parent.is_dir():
        raise ValueError(f"Output parent must exist: {out.parent}")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        temp = Path(tmp)
        payload = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode()
        (temp / "candidates.jsonl").write_bytes(payload)
        summary = {"schema_version": "india-source-candidates-v1", "collected_at_utc": now(),
                   "active_import": False, "candidate_sha256": sha(payload), **report}
        (temp / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        out.mkdir(exist_ok=False)
        for name in ("candidates.jsonl", "summary.json"):
            (temp / name).rename(out / name)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="source", required=True)
    wk = sub.add_parser("wikidata")
    wk.add_argument("--recipe", choices=sorted(RECIPES), required=True)
    wk.add_argument("--limit", type=int, default=200)
    wk.add_argument("--out", type=Path, required=True)
    gi = sub.add_parser("gi")
    gi.add_argument("--pdf", type=Path, required=True)
    gi.add_argument("--expected-count", type=int, required=True)
    gi.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    # Reject output inside live data; candidate packs are kept separately until reviewed.
    path = a.out.resolve()
    live_data = (Path(__file__).resolve().parents[1] / "data").resolve()
    if path == live_data or live_data in path.parents:
        parser.error("Write candidate packs outside live data")
    if path.exists():
        parser.error("Output already exists; choose a fresh directory")
    rows, report = (collect_wikidata(a.recipe, a.limit) if a.source == "wikidata"
                    else collect_gi(a.pdf, a.expected_count))
    print(json.dumps(write_pack(path, rows, report), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
