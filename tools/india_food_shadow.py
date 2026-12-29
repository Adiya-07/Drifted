"""Build a separate, unranked Food review catalog for local play.

No live data writes. The draft questions are specialist-only so they never
enter an ordinary ranked dive. Use an isolated Data/API/SQLite environment.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from engine.catalog import build_catalog, question_fingerprint
from engine.daily import balanced_questions, specialist_question
from tools import india_food_preview, india_food_regional_preview, india_food_broad_preview

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def _source_id(url, prefix="food"):
    return prefix + "-preview-source-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]


def _append_csv(path, rows, fields):
    # Existing source data uses CRLF on some platforms. Preserve file bytes,
    # add a newline if necessary, and append only new rows in the isolated copy.
    with path.open("rb") as stream:
        old = stream.read()
    with path.open("a", newline="", encoding="utf-8") as stream:
        if old and not old.endswith(b"\n"):
            stream.write("\n")
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writerows(rows)


def draft_questions():
    return (india_food_preview.build_preview()["questions"] +
            india_food_regional_preview.build_preview()["questions"] +
            india_food_broad_preview.build_preview()["questions"])


def build_shadow(out, base=DATA, *, drafts=None, category="food", source_prefix=None, existing_repairs=None, pool="regional", source_metadata_for=None, repair_review_only=False):
    if pool not in ("regional", "global"):
        raise ValueError("Unknown preview pool")
    out = Path(out).resolve()
    base = Path(base).resolve()
    if out.exists() or out == base or base in out.parents:
        raise ValueError("Choose a fresh output directory outside the live data")
    if not out.parent.is_dir():
        raise ValueError("Output parent must exist")
    existing_repairs = existing_repairs or {}
    baseline = build_catalog(base)
    baseline_fps = {q["id"]: question_fingerprint(baseline, q) for q in baseline["questions"]}
    drafts = draft_questions() if drafts is None else drafts
    if len({q["id"] for q in drafts}) != len(drafts):
        raise ValueError("Duplicate draft ID")
    if set(baseline_fps) & {q["id"] for q in drafts}:
        raise ValueError("Draft question collides with baseline")
    # Build and verify all content inside a temporary sibling; no production files touched.
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        staged = Path(tmp) / "data"
        shutil.copytree(base, staged)
        manifest_path = staged / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        answers, aliases = [], []
        # Existing-question repairs are appended only to the isolated copy.
        # Give them a separate version and exclude them from ranked planning.
        manifests = {q["id"]:q for q in manifest["questions"]}
        for qid, additions in existing_repairs.items():
            q = manifests[qid]
            if q.get("filmography") or not additions:
                raise ValueError("Unsupported existing-question repair")
            q["version"] += 1
            existing = {a["id"]: a for item in baseline["questions"] if item["id"] == qid for a in item["answers"]}
            q["expected_answers"] += sum(a["id"] not in existing for a in additions)
            q["specialist"] = True
            if repair_review_only:
                q["review_only"] = True
            q["as_of"] = "2026-12-29"
            for a in additions:
                ids = sorted({_source_id(url, "regional-repair") for url in a["source_ids"]})
                for url in a["source_ids"]:
                    rec = {
                        "url":url,"publisher":"Factual reference","kind":"preview-factual-reference",
                        "licence_status":"review_required","note":"Isolated review repair; no source text or media copied."}
                    if source_metadata_for is not None:
                        metadata = source_metadata_for(url)
                        if metadata is not None:
                            if set(metadata) != {"publisher", "licence_status", "note"}:
                                raise ValueError("Invalid source metadata")
                            rec.update(metadata)
                    previous = manifest["sources"].setdefault(_source_id(url,"regional-repair"), rec)
                    if previous != rec:
                        raise ValueError("Source identity collision")
                q["source_ids"] = sorted(set(q["source_ids"]) | set(ids))
                if a["id"] in existing:
                    if a["name"] != existing[a["id"]]["name"] or not a["aliases"]:
                        raise ValueError("Alias repair must preserve existing identity")
                else:
                    answers.append({"answer_id":a["id"],"question_id":qid,"canonical_name":a["name"],"source_ids":"|".join(ids)})
                aliases.extend({"answer_id":a["id"],"alias":v["text"],"basis":"reviewed"} for v in a["aliases"])
        repair_answer_count, repair_alias_count = len(answers), len(aliases)
        for q in drafts:
            qcategory=q.get("category",category)
            prefix=source_prefix or qcategory
            references = set()
            for a in q["answers"]:
                # Source URLs are already constrained by the preview ledger.
                ids = sorted({_source_id(url, prefix) for url in a["source_ids"]})
                for url in a["source_ids"]:
                    sid = _source_id(url, prefix)
                    rec = {"url": url, "publisher": "Factual reference (see URL)",
                           "kind": "preview-factual-reference", "licence_status": "review_required",
                           "note": "Factual name evidence only; unranked draft in isolated copy."}
                    if qcategory == "geography" and url.startswith("https://www.geonames.org/"):
                        rec.update(publisher="GeoNames", licence_status="CC-BY-4.0",
                                   note="GeoNames https://www.geonames.org/; CC BY 4.0 https://creativecommons.org/licenses/by/4.0/; filtered and formatted by Drifted.")
                    elif qcategory == "geography" and url.startswith("https://naturalearth.s3.amazonaws.com/10m_physical/"):
                        rec.update(publisher="Natural Earth", licence_status="public-domain",
                                   note="Natural Earth 1:10m geographic name attributes, filtered and formatted by Drifted; https://www.naturalearthdata.com/about/terms-of-use/.")
                    elif qcategory == "culture" and url.startswith("https://www.wikidata.org/wiki/Q"):
                        rec.update(publisher="Wikidata", licence_status="CC0", note="Structured identity and culture membership evidence; isolated review only.")
                    elif qcategory in ("geography", "cinema", "music", "sports", "lifestyle") and url.startswith("https://www.wikidata.org/wiki/Q"):
                        rec.update(publisher="Wikidata", licence_status="CC0", note="Structured identity and type/country claims; review only." if qcategory == "geography" else ("Structured title/name and film scope or credit claims; review only." if qcategory == "cinema" else ("Structured music identity and scope claims; review only." if qcategory == "music" else "Structured identity and question-specific scope claims; review only.")))
                    if source_metadata_for is not None:
                        metadata = source_metadata_for(url)
                        if metadata is not None:
                            if set(metadata) != {"publisher", "licence_status", "note"}:
                                raise ValueError("Invalid source metadata")
                            rec.update(metadata)
                    previous = manifest["sources"].setdefault(sid, rec)
                    if previous != rec:
                        raise ValueError("Source identity collision")
                references.update(ids)
                answers.append({"answer_id": a["id"], "question_id": q["id"],
                                "canonical_name": a["name"], "source_ids": "|".join(ids)})
                for alias in a["aliases"]:
                    aliases.append({"answer_id": a["id"], "alias": alias["text"], "basis": "reviewed"})
            manifest["questions"].append({
                "id": q["id"], "prompt": q["prompt"], "category": qcategory, "scope": "India" if pool=="regional" else "Global",
                "expected_answers": len(q["answers"]), "version": 1, "as_of": "2026-12-28",
                "accepted_scope": q["accepted_scope"], "source_ids": sorted(references),
                "suffixes": q["suffixes"], "specialist": True, "review_only": True, "rotation_focus": "india" if pool=="regional" else "international",
            })
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        _append_csv(staged/"answers.csv", answers, ["answer_id","question_id","canonical_name","source_ids"])
        _append_csv(staged/"aliases.csv", aliases, ["answer_id","alias","basis"])
        pool_path = staged / "question-pools.json"
        if pool_path.exists():
            mapping = json.loads(pool_path.read_text(encoding="utf-8"))
            mapping.update({q["id"]: pool for q in drafts})
            pool_path.write_text(json.dumps(mapping, indent=2, sort_keys=True)+"\n", encoding="utf-8")
        result = build_catalog(staged)
        fingerprints = {q["id"]: question_fingerprint(result, q) for q in result["questions"]}
        if any(fingerprints.get(qid) != fp for qid, fp in baseline_fps.items() if qid not in existing_repairs):
            raise ValueError("Baseline question fingerprints changed")
        draft_ids = {q["id"] for q in drafts}
        if set(fingerprints) != set(baseline_fps) | draft_ids:
            raise ValueError("Question inventory mismatch")
        review_only_ids = draft_ids | set(existing_repairs)
        if not all(specialist_question(q) for q in result["questions"] if q["id"] in review_only_ids):
            raise ValueError("Unreviewed draft is eligible for daily rotation")
        for seed in (0,1,2,3,4,5,6,7):
            if review_only_ids & set(balanced_questions(result["questions"], seed)):
                raise ValueError("Unreviewed draft selected for ranked plan")
        summary = {"baseline_questions":len(baseline_fps), "unchanged_fingerprints":sum(fingerprints[qid]==fp for qid,fp in baseline_fps.items()),
                   "isolated_repaired_questions":sorted(existing_repairs), "isolated_repair_answer_entries":repair_answer_count,
                   "isolated_repair_aliases":repair_alias_count,
                   "draft_questions":len(drafts), "draft_answer_entries":len(answers)-repair_answer_count,
                   "draft_alias_candidates":len(aliases)-repair_alias_count, "ranked_selection_probe_seeds":8,
                   "active_import":False,
                   "note":"Unranked local review only. No official rarity estimates or player validation; alias acceptance is for review, not promotion."}
        out.mkdir(exist_ok=False)
        staged.rename(out/"data")
        (out/"build").mkdir()
        (out/"summary.json").write_text(json.dumps(summary, indent=2)+"\n",encoding="utf-8")
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(build_shadow(a.out),indent=2))


if __name__ == "__main__":
    main()
