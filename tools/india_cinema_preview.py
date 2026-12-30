"""Validate source packs and build an isolated Indian Cinema & TV review."""
from __future__ import annotations
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import re

from engine.catalog import build_catalog, normalize
from engine.match import AnswerMatcher
from tools.india_cinema_collect import ROOT, OUT, SPECS, QID, STATEMENT, query_for, sha
from tools.india_food_playtest import play, summary
from tools.india_food_shadow import build_shadow

HASH = re.compile(r"[a-f0-9]{64}")
# Explicit source conflicts: a dubbed release is not an original-language
# production. Retain the upstream record and quarantine the membership.
EXCLUSIONS = {
    ("india-films-telugu","Q1001777"): ("Tamil original; Telugu dubbed",
        "https://en.wikipedia.org/wiki/Moondram_Pirai#Release"),
    ("india-films-telugu","Q763144"): ("Tamil original; Telugu dubbed",
        "https://www.gadgets360.com/entertainment/sivaji-the-boss-movie-128436"),
}

# The repository's existing matcher limit applies to all new names.
def usable(s):
    return isinstance(s,str) and 0 < len(s) <= 120 and bool(normalize(s))

def read_source(path=OUT):
    path=Path(path)
    meta=json.loads((path/"summary.json").read_text(encoding="utf8"))
    if (meta["schema"]!="india-cinema-source-v1" or meta["licence"]!="CC0"
            or meta["source"]!="https://query.wikidata.org/sparql" or meta["exhaustive"] is not False):
        raise ValueError("Unexpected cinema source manifest")
    for qid, spec in sorted(meta["questions"].items()):
        if qid not in SPECS or spec["file"]!=qid+".jsonl":
            raise ValueError("Invalid source question")
        witnesses=meta["witnesses"] if SPECS[qid][1]=="credit" else ()
        if spec["query"]!=query_for(qid,meta["limit"],witnesses) or not HASH.fullmatch(spec["query_response_sha256"]):
            raise ValueError("Query specification mismatch")
        data=(path/spec["file"]).read_bytes()
        if sha(data)!=spec["sha256"]:
            raise ValueError("Incorrect source data checksum")
        rows=[json.loads(line) for line in data.decode("utf8").splitlines()]
        if len(rows)!=spec["rows"] or not spec["rows"]<=spec["returned"]<=meta["limit"]:
            raise ValueError("Source count mismatch")
        seen=set()
        for row in rows:
            if (not QID.fullmatch(row["qid"]) or not QID.fullmatch(row["witness"])
                    or row["qid"] in seen or row["source_license"]!="CC0"
                    or row["review_status"]!="source_candidate"
                    or not isinstance(row["labels"],dict)
                    or not isinstance(row["aliases"],dict)
                    or not row["labels"].get("en")):
                raise ValueError("Invalid cinema candidate")
            seen.add(row["qid"])
            if SPECS[qid][1]=="credit":
                if row["witness"] not in witnesses:
                    raise ValueError("Unregistered film witness")
            elif row["qid"]!=row["witness"]:
                raise ValueError("Film witness identity mismatch")
            if len(row["statements"])!=3 or not all(
                (m:=STATEMENT.fullmatch(s)) and m[1].upper()==row["witness"] for s in row["statements"]):
                raise ValueError("Invalid witness statements")
        yield qid,rows

def draft_questions(path=OUT):
    drafts=[]; blocked=[]
    for qid, rows in read_source(path):
        # Do not collapse distinct entities based on title similarity.
        # Only exact source labels are eligible in this local preview.
        # Other aliases, including machine-generated transliterations, remain
        # source evidence requiring question-specific review.
        key_owners=defaultdict(set)
        candidates={}
        for row in rows:
            if (qid,row["qid"]) in EXCLUSIONS:
                blocked.append((qid,row["qid"],EXCLUSIONS[qid,row["qid"]][0]));continue
            label=row["labels"]["en"]
            if not usable(label):
                blocked.append((qid,row["qid"],"invalid primary label"));continue
            labels=set(s for s in row["labels"].values() if usable(s))
            for value in labels:
                key_owners[normalize(value)].add(row["qid"])
            candidates[row["qid"]]=(row,label,labels)
        answers=[]
        for entity,(row,label,labels) in sorted(candidates.items()):
            if len(key_owners[normalize(label)])!=1:
                blocked.append((qid,entity,"ambiguous primary title/name"));continue
            aliases=[{"text":s,"basis":"reviewed"} for s in sorted(labels)
                     if normalize(s)!=normalize(label) and len(key_owners[normalize(s)])==1]
            answers.append({"id":f"cinema-review-{qid}-{entity.lower()}","name":label,
                            "aliases":aliases,"source_ids":sorted({"https://www.wikidata.org/wiki/"+row["qid"],
                                                                    "https://www.wikidata.org/wiki/"+row["witness"]})})
        if len(answers)<20:
            blocked.append((qid,"","fewer than 20 unambiguous labels"));continue
        prompt, mode, target=SPECS[qid]
        scope={"language":"Indian-origin film with this original language; dubbed releases alone do not qualify.",
               "genre":"Indian-origin film explicitly classified in the requested genre.",
               "credit":"A human credited in the requested role in an Indian-origin film; profession or nationality alone is insufficient.",
               "tv":"Indian-origin television series, not individual episodes or films."}[mode]
        drafts.append({"id":qid,"prompt":prompt,"category":"cinema","accepted_scope":scope,
                       "suffixes":[],"answers":answers,"preview_status":"new_candidate"})
    return drafts,blocked

def review_catalog(path=OUT, base=ROOT/"data"):
    existing=build_catalog(base)
    index={q["id"]:q for q in existing["questions"]}
    with (ROOT/"docs/planning/india-global-inventory.csv").open(encoding="utf8",newline="") as f:
        ids=[r["question_id"] for r in csv.DictReader(f) if r["theme"]=="cinema" and r["proposed_pool"]=="india"]
    drafts,blocked=draft_questions(path)
    questions=[dict(index[qid],preview_status="existing_unmodified") for qid in ids]+drafts
    if len({q["id"] for q in questions})!=len(questions):
        raise ValueError("Duplicate question ID")
    return {"questions":questions,"blocked":blocked}

# Explicit negatives exercise country and credit scope. Suggestions do not award
# points; this is a deterministic regression set, not real-world accuracy.
NEGATIVES = {
    "india-film-actor":["Hollywood","India","Film actor"],
    "india-film-director":["Director","India"],
    "india-film-producer":["Producer","India"],
    "india-film-screenwriter":["Screenwriter","India"],
    "india-film-cinematographer":["Cinematography","India"],
    "india-tv-series":["The Office US","Breaking Bad","Game of Thrones"],
    "india-films-telugu":["Moondram Pirai","Vasantha Kokila","Sivaji","Titanic (1997 film)"],
}

def diagnose(c):
    m=AnswerMatcher(c)
    total=exact=controls=bad=0
    for q in c["questions"]:
        if q["preview_status"]!="new_candidate":continue
        for a in q["answers"]:
            for label in [a["name"]]+[v["text"] for v in a["aliases"]]:
                total+=1
                result=m.validate(q["id"],label)
                exact+=result["status"]=="accepted" and result["answer"]["id"]==a["id"]
        for wrong in NEGATIVES.get(q["id"],["The Godfather","Titanic (1997 film)","Inception (2010 film)"]):
            controls+=1
            bad+=m.validate(q["id"],wrong)["status"]=="accepted"
    return dict(seeded_label_regressions=total,direct_identity_matches=exact,
                fixed_negative_controls=controls,false_accepts=bad,blocked_records=len(c["blocked"]))

def main():
    import sys
    if hasattr(sys.stdout,"reconfigure"):sys.stdout.reconfigure(encoding="utf8")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--summary",action="store_true");p.add_argument("--list",action="store_true")
    p.add_argument("--question");p.add_argument("--count",type=int,default=7);p.add_argument("--seed",type=int)
    p.add_argument("--shadow-out",type=Path)
    a=p.parse_args();c=review_catalog()
    if not 1<=a.count<=len(c["questions"]):p.error("Invalid question count")
    if a.summary:
        print(json.dumps(dict(**summary(c),**diagnose(c)),indent=2));return
    if a.list:
        for q in c["questions"]:print(q["id"],q["prompt"],len(q["answers"]),q["preview_status"],sep="\t")
        return
    if a.shadow_out:
        print(json.dumps(build_shadow(a.shadow_out,drafts=[q for q in c["questions"] if q["preview_status"]=="new_candidate"]),indent=2));return
    play(c,a.count,a.seed,a.question,title="INDIA CINEMA REVIEW")

if __name__=="__main__":main()
