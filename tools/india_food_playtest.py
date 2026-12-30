"""Isolated, unranked 41-prompt Food playtest; never writes live data or observations."""
from __future__ import annotations
import argparse
import csv
import json
import random
import sys
from pathlib import Path

from engine.catalog import build_catalog
from engine.match import AnswerMatcher
from tools import india_food_preview as street, india_food_regional_preview as regional, india_food_broad_preview as broad

ROOT=Path(__file__).resolve().parents[1]
INVENTORY=ROOT/"docs"/"planning"/"india-global-inventory.csv"

def build_preview():
    existing=build_catalog(ROOT/"data")
    by_id={q["id"]:q for q in existing["questions"]}
    with INVENTORY.open(encoding="utf-8",newline="") as f:
        ids=[r["question_id"] for r in csv.DictReader(f)
             if r["theme"]=="food" and r["proposed_pool"]=="india"]
    questions=[dict(by_id[qid],preview_status="existing_unmodified") for qid in ids]
    for catalog in (street.build_preview(),regional.build_preview(),broad.build_preview()):
        questions.extend(dict(q,preview_status="new_candidate") for q in catalog["questions"])
    if len({q["id"] for q in questions})!=len(questions):
        raise ValueError("Duplicate question identity in Food preview")
    return {"questions":questions}

def summary(catalog):
    q=catalog["questions"]
    new=[v for v in q if v["preview_status"]=="new_candidate"]
    return {"questions":len(q),"existing_unmodified":len(q)-len(new),
            "new_candidate_prompts":len(new),
            "new_candidate_memberships":sum(len(v["answers"]) for v in new),
            "existing_memberships":sum(len(v["answers"]) for v in q if v["preview_status"]=="existing_unmodified"),
            "active_import":False,"ranked":False,"human_reviewed":False}

def play(catalog, count, seed, question_id=None, input_fn=input, output_fn=print, *, theme="FOOD", title=None):
    matcher=AnswerMatcher(catalog)
    questions=catalog["questions"]
    if question_id:
        questions=[q for q in questions if q["id"]==question_id]
        if not questions:
            raise ValueError("Unknown preview question")
    else:
        questions=random.Random(seed).sample(questions,min(count,len(questions)))
    output_fn((title or f"INDIA {theme} REVIEW")+" • Unranked preview; no points, history, or player data saved.")
    accepted=attempted=0
    for no,q in enumerate(questions,1):
        output_fn(f"\n{no}/{len(questions)}  {q['prompt']}")
        output_fn(f"({q['preview_status'].replace('_',' ')})")
        try:
            raw=input_fn("Your answer (:pass / :quit): ").strip()
        except (EOFError,KeyboardInterrupt):
            break
        if raw==":quit":
            break
        if raw==":pass":
            continue
        attempted+=1
        result=matcher.validate(q["id"],raw)
        status=result["status"]
        if status=="accepted":
            accepted+=1
            output_fn("Recognized: "+result["answer"]["name"])
        elif status=="confirm":
            output_fn("Possible spelling matches (not auto-accepted): "+", ".join(a["name"] for a in result["candidates"]))
        else:
            output_fn("Not recognized: this may be a valid missing answer, not a wrong answer.")
    output_fn(f"\nRecognized {accepted}/{attempted} attempted answers. This is a recognition check, not a score.")
    return {"accepted":accepted,"attempted":attempted}

def main():
    if hasattr(sys.stdout,"reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list",action="store_true")
    parser.add_argument("--summary",action="store_true")
    parser.add_argument("--question")
    parser.add_argument("--count",type=int,default=7)
    parser.add_argument("--seed",type=int)
    args=parser.parse_args()
    if not 1<=args.count<=41:
        parser.error("--count must be 1–41")
    catalog=build_preview()
    if args.summary:
        print(json.dumps(summary(catalog),indent=2));return
    if args.list:
        for q in catalog["questions"]:
            print(f"{q['id']}\t{q['preview_status']}\t{len(q['answers'])}\t{q['prompt']}")
        return
    play(catalog,args.count,args.seed,args.question)

if __name__=="__main__":
    main()
