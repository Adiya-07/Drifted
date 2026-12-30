"""41 India geography questions in terminal-only unranked review."""
from __future__ import annotations
import argparse,csv,json
from tools.india_geo_collect import ROOT
from tools.india_geo_preview import build_preview,summary
from tools.india_food_playtest import play
from engine.catalog import build_catalog

def review_catalog():
    base=build_catalog(ROOT/"data")
    by_id={q["id"]:q for q in base["questions"]}
    with (ROOT/"docs"/"planning"/"india-global-inventory.csv").open(encoding="utf8",newline="") as f:
        ids=[r["question_id"] for r in csv.DictReader(f)
             if r["theme"]=="geography" and r["proposed_pool"]=="india"]
    draft=build_preview()
    draft["questions"]=[dict(by_id[q],preview_status="existing_unmodified") for q in ids]+[
        dict(q,preview_status="new_candidate") for q in draft["questions"]]
    if len({q["id"] for q in draft["questions"]})!=len(draft["questions"]):raise ValueError("Duplicate geography question")
    return draft
def main():
    import sys
    if hasattr(sys.stdout,"reconfigure"):sys.stdout.reconfigure(encoding="utf-8")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--summary",action="store_true");p.add_argument("--list",action="store_true")
    p.add_argument("--question");p.add_argument("--count",type=int,default=7);p.add_argument("--seed",type=int)
    a=p.parse_args();c=review_catalog()
    if not 1<=a.count<=41:p.error("count must be 1–41")
    if a.summary:
        data=summary({"questions":[q for q in c["questions"] if q["preview_status"]=="new_candidate"],"skipped":c["skipped"]})
        data.update(total_india_geography_questions=len(c["questions"]),existing_unmodified=19)
        print(json.dumps(data,indent=2));return
    if a.list:
        for q in c["questions"]:print(q["id"],q["prompt"],len(q["answers"]),q["preview_status"],sep="\t")
        return
    play(c,a.count,a.seed,a.question,title="INDIA GEOGRAPHY REVIEW")
if __name__=="__main__":
    main()
