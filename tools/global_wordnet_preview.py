"""Project a reviewed Open English WordNet food subset into an isolated catalog."""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re

from engine import daily, pools
from engine.catalog import build_catalog, normalize
from engine.match import AnswerMatcher
from tools.india_food_shadow import build_shadow

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "docs/planning/global-wordnet/food.json"
SOURCE = "https://github.com/globalwordnet/english-wordnet/blob/main/src/yaml/noun.food.yaml"
BLOB = "953e1f0e94b6177eaa423e8dbb2ede6d75df2b62"
LICENSE = "CC-BY-4.0 + Princeton WordNet License"
ROOTS = {
    "p4-breads": {"07695101-n"},
    "p6-cheeses": {"07866305-n"},
    "p7-cakes": {"07644479-n"},
    "p6-pasta-shapes": {"07714660-n"},
    "p4-sauces": {"07845388-n"},
    "casual-vegetables": {"07723196-n"},
    "p4-pulses": {"07724791-n", "07724543-n"},
    "casual-spices-herbs": {"07827392-n", "07828160-n"},
}
SYNSET = re.compile(r"\d{8}-n\Z")


def read_pack(pack=PACK, *, source=SOURCE, blob=BLOB, schema="wordnet-food-review-v1", roots=ROOTS):
    data = json.loads(Path(pack).read_text(encoding="utf8"))
    if (data["schema"], data["source"], data["blob_sha1"], data["licence"]) != (
        schema, source, blob, LICENSE
    ) or not re.fullmatch(r"[a-f0-9]{64}", data["raw_sha256"]):
        raise ValueError("Unexpected WordNet provenance")
    seen = set()
    for row in data["rows"]:
        q, i, path = row["question"], row["synset"], row["path"]
        if (q, i) in seen or q not in roots or len(path) < 2 or path[0] != i or path[-1] not in roots[q] or any(not SYNSET.fullmatch(x) for x in path) or len(set(path)) != len(path):
            raise ValueError("Invalid WordNet evidence path")
        seen.add((q, i))
        if not row["selected"] or not set(map(normalize, row["selected"])) <= set(map(normalize, row["members"])):
            raise ValueError("Selected spelling has no source evidence")
        if any(q != "p4-sauces" or alias != row["selected"][0] + " sauce" for alias in row.get("editorial_aliases", [])):
            raise ValueError("Invalid editorial suffix alias")
    return data


def verify_source(raw, pack=PACK, **spec):
    """Optional reproducibility check; only this command needs PyYAML."""
    import yaml

    data = read_pack(pack, **spec)
    raw = Path(raw).read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if blob != data["blob_sha1"] or hashlib.sha256(raw).hexdigest() != data["raw_sha256"]:
        raise ValueError("Upstream source hash mismatch")
    source = yaml.load(raw, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
    for row in data["rows"]:
        if row["members"] != source[row["synset"]]["members"]:
            raise ValueError("Source members mismatch")
        for child, parent in zip(row["path"], row["path"][1:]):
            if parent not in source[child].get("hypernym", []):
                raise ValueError("Invalid source hypernym")
    return len(data["rows"])


def metadata(url, *, source=SOURCE, blob=BLOB):
    if url != source:
        raise ValueError("Unexpected WordNet reference")
    return {
        "publisher": "Open English WordNet team; Princeton University WordNet",
        "licence_status": LICENSE,
        "note": "Selected and formatted synset members from Open English WordNet ("
        + blob + "); attribution: https://github.com/globalwordnet/english-wordnet/blob/main/LICENSE.md; "
        "CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ and Princeton WordNet License; "
        "see docs/licenses/open-english-wordnet-LICENSE.md and WNDB_License.txt. Unranked editorial review.",
    }


def repairs(catalog, data, *, roots=ROOTS):
    questions = {q["id"]: q for q in catalog["questions"]}
    result = defaultdict(list)
    held = []
    for qid in roots:
        q = questions[qid]
        owners = defaultdict(set)
        existing = {a["id"]: a for a in q["answers"]}
        for a in existing.values():
            for text in [a["name"], *[v["text"] for v in a["aliases"]]]:
                owners[normalize(text)].add(a["id"])
        for r in data["rows"]:
            if r["question"] != qid:
                continue
            target = r["existing_target"]
            selected = r["selected"] + r.get("editorial_aliases", [])
            keys = [normalize(x) for x in selected]
            found = set().union(*(owners[k] for k in keys))
            if target:
                matches = [a for a in existing.values() if a["name"] == target]
                if len(matches) != 1:
                    raise ValueError(f"Missing explicit alias target: {qid}/{target}")
                a = matches[0]
                aid = a["id"]
                if found - {aid}:
                    held.append([qid, r["synset"], "alias collision"])
                    continue
                name = a["name"]
                aliases = [x for x, k in zip(selected, keys) if not owners[k]]
                if not aliases:
                    continue
            else:
                if found:
                    held.append([qid, r["synset"], "existing spelling; no inferred identity"])
                    continue
                name, *aliases = selected
                aid = qid + "-oewn-" + r["synset"]
            unique = {}
            for v in aliases:
                if normalize(v) != normalize(name):
                    unique.setdefault(normalize(v), v)
            if not target or unique:
                result[qid].append({"id": aid, "name": name, "aliases": [
                    {"text": v, "basis": "reviewed"} for v in unique.values()
                ], "source_ids": [data["source"]]})
                for k in [normalize(name), *unique]:
                    owners[k].add(aid)
    return dict(result), held


# Separate spelling/scope probes; known examples are regression checks, not a
# random sample of actual players or a held-out accuracy claim.
PROBES = {
    "p4-breads": (["banana bread", "French bread", "kaiser roll", "matzah", "injera", "pumpernickel", "hot cross bun"], ["meatloaf", "fish loaf", "pasta", "potato"]),
    "p6-cheeses": (["double cream", "Emmentaler", "chevre", "Gruyère", "Paneer"], ["cheesecake", "grated cheese", "pizza", "milk"]),
    "p7-cakes": (["rock cake", "petit four", "rum baba", "Madeira sponge", "Butter cake"], ["tortilla", "waffle", "doughnut", "biscuit"]),
    "p6-pasta-shapes": (["gnocchi", "bowtie pasta", "lasagne", "linguini", "Fusilli"], ["fettuccine Alfredo", "marinara sauce", "bread", "rice"]),
    "p4-sauces": (["pasta sauce", "curry sauce", "Mornay sauce", "marinara sauce", "harissa"], ["cooked spaghetti", "mustard seed", "potato", "salad"]),
    "casual-vegetables": (["romaine lettuce", "sunchoke", "celtuce", "bok choi", "plantain", "chayote"], ["french fries", "mashed potato", "potato soup", "cake"]),
    "p4-pulses": (["turtle bean", "golden gram", "goa bean", "kollu parupu", "snow pea"], ["rice", "cashew", "mustard seed", "soup"]),
    "casual-spices-herbs": (["winter savory", "fines herbes", "costmary", "cumin", "summer savoury"], ["tea bag", "black tea", "tea", "comfrey"]),
}


def measure(old, new, probes=PROBES):
    a, b = AnswerMatcher(old), AnswerMatcher(new)
    report = {}
    for qid, (pos, neg) in probes.items():
        def status(m, val):
            return m.validate(qid, val)["status"]
        report[qid] = {
            "positive": [[v, status(a, v), status(b, v)] for v in pos],
            "negative": [[v, status(a, v), status(b, v)] for v in neg],
        }
        if any(x[1] != "accepted" and x[2] == "accepted" for x in report[qid]["negative"]):
            raise ValueError(f"New false accept: {qid}")
    return report


def run(out, base=ROOT/"data", *, pack=PACK, source=SOURCE, blob=BLOB,
        schema="wordnet-food-review-v1", roots=ROOTS, probes=PROBES):
    old = build_catalog(base)
    mapping = pools.load(base, old)
    if any(mapping[qid] != "global" for qid in roots):
        raise ValueError("WordNet review must remain global")
    data = read_pack(pack, source=source, blob=blob, schema=schema, roots=roots)
    additions, held = repairs(old, data, roots=roots)
    report = build_shadow(out, base, drafts=[], existing_repairs=additions,
                          pool="global", source_metadata_for=lambda url: metadata(url, source=source, blob=blob),
                          repair_review_only=True)
    new = build_catalog(Path(out)/"data")
    report.update(rows=len(data["rows"]), held=held, diagnostics=measure(old, new, probes))
    old_match, new_match = AnswerMatcher(old), AnswerMatcher(new)
    checked = 0
    for q in old["questions"]:
        if q["id"] not in additions:
            continue
        for a in q["answers"]:
            for value in [a["name"], *[v["text"] for v in a["aliases"] if v["basis"] == "reviewed"]]:
                if old_match.validate(q["id"], value) != new_match.validate(q["id"], value):
                    raise ValueError(f"Changed existing recognition: {q['id']}/{value}")
                checked += 1
    report["existing_inputs_preserved"] = checked
    (Path(out)/"wordnet-review.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf8")
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    p.add_argument("--base", type=Path, default=ROOT/"data")
    p.add_argument("--verify-source", type=Path)
    a = p.parse_args()
    if a.verify_source:
        print("Verified source records:", verify_source(a.verify_source))
    if a.out:
        print(json.dumps(run(a.out,a.base),indent=2))
    if not a.out and not a.verify_source:
        p.error("Specify --out or --verify-source")


if __name__ == "__main__":
    main()
