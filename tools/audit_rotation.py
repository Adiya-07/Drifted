"""Operator-only simulation of the deterministic reference calendar.

Run from the project root: python -m tools.audit_rotation --start 2026-12-25 --days 30
Does not open or modify any player database.
"""
from argparse import ArgumentParser
from collections import Counter
from datetime import date,timedelta
import json
from pathlib import Path
from engine import daily,estimates
from engine.catalog import build_catalog


def simulate(catalog, start, days):
    by_id={q["id"]:q for q in catalog["questions"]}
    history=[];uses=Counter();focus=Counter();adjacent=[];cooldown=[];ceilings=[];challenging=[]
    for offset in range(days):
        day=start+timedelta(days=offset)
        ids=daily.default_questions(catalog,day)
        current=set(ids)
        challenging.append(len(current & daily.CHALLENGING))
        if history:
            adjacent.append(len(current & history[-1]))
            cooldown.append(len(current & set().union(*history[-daily.ROTATION_COOLDOWN_DAYS:])))
        history.append(current);uses.update(ids);focus.update(daily.rotation_focus(by_id[qid]) for qid in ids)
        ceilings.append(sum(max((estimates.POINTS[t]//10 for t in estimates.for_question(by_id[qid]).values()),default=daily.STARTER_POINTS) for qid in ids))
    return {
        "start":start.isoformat(),"days":days,
        "eligible_casual_prompts":sum(bool(daily.round_pool(q)) and not daily.specialist_question(q) for q in by_id.values()),
        "unique_prompts":len(uses),
        "focus_slots":dict(focus),
        "mean_consecutive_day_repeats":round(sum(adjacent)/len(adjacent),3) if adjacent else 0,
        "max_consecutive_day_repeats":max(adjacent,default=0),
        "days_with_7_day_cooldown_repeats":sum(n>0 for n in cooldown),
        "max_editorially_challenging_prompts":max(challenging,default=0),
        "days_with_multiple_editorially_challenging_prompts":sum(n>1 for n in challenging),
        "estimated_score_ceiling_min":min(ceilings),"estimated_score_ceiling_max":max(ceilings),
        "most_used":uses.most_common(10),
        "note":"Reference calendar only; published operator-curated history can alter selection. Estimated ceilings are not actual player scores."
    }


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--start",type=date.fromisoformat,default=daily._clock().date())
    parser.add_argument("--days",type=int,default=30)
    args=parser.parse_args()
    if not 1<=args.days<=366 or args.start.toordinal()+args.days-1>date.max.toordinal():
        parser.error("Choose 1–366 days within the supported calendar.")
    catalog=build_catalog(Path(__file__).resolve().parents[1]/"data")
    print(json.dumps(simulate(catalog,args.start,args.days),indent=2))

if __name__=="__main__":
    main()
