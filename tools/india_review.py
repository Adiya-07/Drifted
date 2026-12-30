"""Combine regional candidate banks in an isolated, playable review catalog."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from engine.catalog import build_catalog, normalize
from engine.match import AnswerMatcher
from engine import pools, practice
from tools import india_food_playtest, india_geo_playtest, india_cinema_preview, india_music_preview, india_final_preview
from tools.india_food_shadow import build_shadow
from tools import india_review_repairs

ROOT = Path(__file__).resolve().parents[1]

def drafts():
    groups = {
        "food": india_food_playtest.build_preview(),
        "geography": india_geo_playtest.review_catalog(),
        "cinema": india_cinema_preview.review_catalog(),
        "music": india_music_preview.review_catalog(),
        "sports": india_final_preview.review_catalog("sports"),
        "lifestyle": india_final_preview.review_catalog("lifestyle"),
    }
    return [dict(q, category=theme) for theme, group in groups.items()
            for q in group["questions"] if q["preview_status"] == "new_candidate"]

def diagnostics(catalog, fixture="india_review_probes.csv"):
    matcher = AnswerMatcher(catalog)
    by_id = {q["id"]: q for q in catalog["questions"]}
    rows = []
    totals = defaultdict(Counter)
    with (ROOT / "tests/fixtures" / fixture).open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            qid, raw, expected = row["question_id"], row["input"], row["expected"]
            theme = practice.theme_for(by_id[qid])
            result = matcher.validate(qid, raw)
            names = [result["answer"]["name"]] if result["status"] == "accepted" else [x["name"] for x in result.get("candidates", [])]
            correct = bool({normalize(e) for e in expected.split("|")} & {normalize(n) for n in names})
            if not expected:
                outcome = "false_accept" if result["status"] == "accepted" else "negative_rejected"
            elif correct:
                outcome = "direct" if result["status"] == "accepted" else "correct_suggestion"
            else:
                outcome = "positive_miss_or_wrong_identity"
            totals[theme][outcome] += 1
            rows.append({**row, "theme": theme, "outcome": outcome, "status": result["status"], "candidates": names,
                         "known_exact_input": normalize(raw) in matcher.index[qid]})
    return {"editorial_probes": len(rows), "by_theme": {k:dict(v) for k,v in sorted(totals.items())},
            "review_queue": [r for r in rows if r["outcome"] in ("false_accept","positive_miss_or_wrong_identity")],
            "unseen_exact_inputs": sum(not r["known_exact_input"] for r in rows),
            "human_independent_review": False, "activation": False}

def run(out):
    candidates = drafts()
    repairs = india_review_repairs.apply_to_drafts(candidates, build_catalog(ROOT/"data"), india_review_repairs.load())
    summary = build_shadow(out, drafts=candidates, existing_repairs=repairs)
    catalog = build_catalog(Path(out)/"data")
    mapping = pools.load(Path(out)/"data", catalog)
    counts = {mode: dict(Counter(practice.theme_for(q) for q in pools.select(catalog["questions"],mode,mapping))) for mode in pools.MODES}
    report = {**summary, "pools": counts, "diagnostics": diagnostics(catalog),
              "fresh_diagnostics": diagnostics(catalog, "india_review_fresh_probes.csv")}
    (Path(out)/"review.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return report

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    result = run(parser.parse_args().out)
    print(json.dumps({k:({n:v for n,v in value.items() if n!="review_queue"} if k in ("diagnostics","fresh_diagnostics") else value) for k,value in result.items()}, indent=2))
