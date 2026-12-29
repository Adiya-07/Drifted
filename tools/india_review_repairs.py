"""Small, source-backed review-only repair ledger; never edits live data."""
import json
from collections import defaultdict
from pathlib import Path
from engine.catalog import normalize

ROOT = Path(__file__).resolve().parents[1]

def load():
    return json.loads((ROOT/"docs/planning/india-recognition-repairs.json").read_text(encoding="utf-8"))

def apply_to_drafts(drafts, baseline, rows):
    index = {q["id"]: q for q in drafts}
    existing = {q["id"]: q for q in baseline["questions"]}
    repairs = defaultdict(list)
    for r in rows:
        qid = r["question_id"]
        q = index.get(qid) or existing[qid]
        current = q["answers"] + repairs.get(qid, [])
        labels = {normalize(label): {a["id"] for a in current
                   if normalize(label) in {normalize(a["name"]), *(normalize(x["text"]) for x in a["aliases"])}}
                  for label in [r["name"], *r["aliases"]]}
        target = r.get("target_id")
        if r.get("canonical_replacement"):
            replacement = normalize(r["canonical_replacement"])
            labels[replacement] = {a["id"] for a in q["answers"] if replacement in {normalize(a["name"]), *(normalize(x["text"]) for x in a["aliases"])}}
        if any(ids - ({target} if target else set()) for ids in labels.values()):
            raise ValueError(f"Repair conflicts with existing identity: {qid}/{r['name']}")
        if target:
            if qid not in index:
                raise ValueError("Existing-question alias repairs are not enabled here")
            a = next(a for a in q["answers"] if a["id"] == target)
            if a["name"] != r["name"]:
                raise ValueError("Repair target canonical name changed")
            a["name"] = r.get("canonical_replacement", a["name"])
            a["source_ids"] = sorted(set(a["source_ids"]) | {r["url"]})
            a["aliases"].extend({"text":v,"basis":"reviewed"} for v in r["aliases"]
                                if v not in {x["text"] for x in a["aliases"]})
        else:
            a = {"id":r["id"],"name":r["name"],"source_ids":[r["url"]],
                 "aliases":[{"text":v,"basis":"reviewed"} for v in r["aliases"]]}
            if qid in index:
                q["answers"].append(a)
            else:
                repairs[qid].append(a)
    return dict(repairs)
