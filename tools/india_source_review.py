"""Read-only merge and review of collected CC0 candidate packs (no gameplay writes)."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from engine.catalog import normalize, build_catalog
from tools.india_source_collect import QID, sha

ROOT = Path(__file__).resolve().parents[1]


def load_pack(folder):
    meta = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    raw = (folder / "candidates.jsonl").read_bytes()
    if (meta.get("schema_version") != "india-source-candidates-v1" or meta.get("active_import") is not False
            or meta.get("license") != "CC0" or meta.get("candidate_sha256") != sha(raw)):
        raise ValueError(f"Untrusted, altered, or unlicensed candidate pack: {folder}")
    rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
    expected = meta.get("exported_entities", meta.get("exported_candidates"))
    if len(rows) != expected:
        raise ValueError("Candidate count mismatch")
    seen = set()
    for row in rows:
        eid = row.get("entity_id", "")
        if (not eid.startswith("wd:") or not QID.fullmatch(eid[3:]) or eid in seen
                or row.get("source_license") != "CC0" or row.get("review_status") != "candidate_unreviewed"
                or row.get("source_url") != "https://www.wikidata.org/wiki/" + eid[3:]
                or row.get("theme") not in {"food", "culture", "geography", "music", "cinema", "sports", "lifestyle"}
                or not normalize(row.get("canonical", "")) or not isinstance(row.get("labels"), dict)
                or not isinstance(row.get("aliases"), dict)):
            raise ValueError(f"Invalid candidate row: {eid}")
        seen.add(eid)
    return meta, rows


def merge(packs, catalog):
    entities = {}
    for meta, rows in packs:
        for row in rows:
            eid = row["entity_id"]
            e = entities.setdefault(eid, {"entity_id": eid, "canonical_options": set(), "themes": set(),
                 "labels_by_language": defaultdict(set), "source_urls": set(), "provenance": set(),
                 "proposed_question_ids": set()})
            e["canonical_options"].add(row["canonical"])
            e["themes"].add(row["theme"])
            e["source_urls"].add(row["source_url"])
            e["provenance"].add((row["recipe"], meta["candidate_sha256"]))
            e["proposed_question_ids"].update(row.get("proposed_question_ids", []))
            for lang, label in row["labels"].items():
                if normalize(label):
                    e["labels_by_language"][lang].add(label)
            for lang, labels in row["aliases"].items():
                for label in labels:
                    if normalize(label):
                        e["labels_by_language"][lang].add(label)
    current = defaultdict(set)
    for q in catalog["questions"]:
        for answer in q["answers"]:
            for label in [answer["name"]] + [a["text"] for a in answer["aliases"] if a["basis"] == "reviewed"]:
                if normalize(label):
                    current[normalize(label)].add((q["id"], answer["id"]))
    keys = defaultdict(set)
    for eid, e in entities.items():
        for values in e["labels_by_language"].values():
            for v in values:
                keys[normalize(v)].add(eid)
    merged = []
    for eid, e in sorted(entities.items(), key=lambda p: int(p[0][4:])):
        labels = e["labels_by_language"]
        overlaps = set()
        for value in e["canonical_options"]:
            overlaps.update(current.get(normalize(value), ()))
        ambiguous = sorted({normalize(v) for values in labels.values() for v in values if len(keys[normalize(v)]) > 1})
        merged.append({"entity_id": eid, "canonical_options": sorted(e["canonical_options"]),
                       "themes": sorted(e["themes"]), "labels_by_language": {k: sorted(v) for k, v in sorted(labels.items())},
                       "source_urls": sorted(e["source_urls"]),
                       "provenance": [{"recipe": r, "pack_sha256": s} for r, s in sorted(e["provenance"])],
                       "proposed_question_ids": sorted(e["proposed_question_ids"]),
                       "canonical_name_overlaps": [{"question_id": q, "answer_id": a} for q, a in sorted(overlaps)],
                       "ambiguous_normalized_keys": ambiguous, "review_status": "candidate_unreviewed"})
    themes = Counter(t for e in merged for t in e["themes"])
    return merged, {"input_records": sum(len(rows) for _, rows in packs),
                    "unique_entity_ids": len(merged), "theme_entity_counts": dict(sorted(themes.items())),
                    "entities_with_existing_canonical_name_overlap": sum(bool(e["canonical_name_overlaps"]) for e in merged),
                    "ambiguous_normalized_keys": sum(len(v)>1 for v in keys.values()),
                    "note": "Overlaps are identity-review hints, not approved matches. Cross-theme counts can overlap.",
                    "active_import": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("packs", type=Path, nargs="+")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    data = ROOT / "data"
    if out == data or data in out.parents:
        p.error("Write review packs outside live data")
    if out.exists():
        p.error("Output already exists")
    rows, meta = merge([load_pack(f) for f in a.packs], build_catalog(data))
    out.mkdir(exist_ok=False)
    payload = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True)+"\n" for r in rows).encode()
    (out/"merged-candidates.jsonl").write_bytes(payload)
    meta["merged_sha256"] = sha(payload)
    (out/"summary.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
