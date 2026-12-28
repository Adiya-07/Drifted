"""Offline, unranked source-backed Indian Music preview."""
import argparse,csv,json,re
from pathlib import Path
from collections import defaultdict
from engine.catalog import build_catalog,normalize
from engine.match import AnswerMatcher
from tools.india_music_collect import ROOT,OUT,SPECS,query_for,QID,sha
from tools.india_food_playtest import play,summary
from tools.india_food_shadow import build_shadow

# Review holds: obviously suspect ancient-person credits, and a known dubbed
# Tamil film used as the Telugu witness. Never silently promote an alternative.
SUSPECT_COMPOSERS={"Q9045","Q35900"}
BAD_TELUGU_WITNESSES={"Q763144","Q1001777"}

def review_catalog(path=OUT):
    path=Path(path);m=json.loads((path/"summary.json").read_text(encoding="utf8"))
    if m["schema"]!="india-music-source-v1" or m["licence"]!="CC0" or m["exhaustive"] is not False or m["source"]!="https://query.wikidata.org/sparql":
        raise ValueError("Invalid source manifest")
    for q,s in m["queries"].items():
        if s["query"]!=query_for(q,m["limit"]) or not re.fullmatch("[a-f0-9]{64}",s["response_sha256"]):raise ValueError("Source query mismatch")
    groups=defaultdict(dict)
    for name,meta in m["files"].items():
        if not re.fullmatch(r"music-\d+\.jsonl",name):raise ValueError("Invalid source filename")
        data=(path/name).read_bytes()
        if sha(data)!=meta["sha256"]:raise ValueError("Source checksum mismatch")
        rows=[json.loads(v) for v in data.decode("utf8").splitlines()]
        if len(rows)!=meta["rows"]:raise ValueError("Source row count mismatch")
        for row in rows:
            q,i,w=row["question_id"],row["qid"],row["witness"]
            if q not in m["queries"] or not QID.fullmatch(i) or not QID.fullmatch(w) or i in groups[q] or ("-composer-" not in q and i!=w):
                raise ValueError("Invalid music evidence")
            groups[q][i]=row
    drafts=[];blocked=[]
    for q,entities in groups.items():
        owners=defaultdict(set)
        def valid(v):return isinstance(v,str) and len(v)<=120 and bool(normalize(v))
        for i,row in entities.items():
            for v in row["labels"].values():
                if valid(v):owners[normalize(v)].add(i)
        answers=[]
        for i,row in entities.items():
            if ("-composer-" in q and i in SUSPECT_COMPOSERS) or (q=="india-music-composer-telugu" and row["witness"] in BAD_TELUGU_WITNESSES):
                blocked.append((q,i));continue
            label=row["labels"].get("en","")
            if not valid(label) or len(owners[normalize(label)])!=1:
                blocked.append((q,i));continue
            alias={v for v in row["labels"].values() if valid(v) and normalize(v)!=normalize(label) and owners[normalize(v)]=={i}}
            answers.append({"id":f"music-review-{q}-{i.lower()}","name":label,"aliases":[{"text":v,"basis":"reviewed"} for v in sorted(alias)],
                            "source_ids":sorted({"https://www.wikidata.org/wiki/"+i,"https://www.wikidata.org/wiki/"+row["witness"]})})
        if len(answers)>=20:
            drafts.append({"id":q,"prompt":SPECS[q][0],"category":"music","accepted_scope":SPECS[q][2],"suffixes":[],
                           "answers":answers,"preview_status":"new_candidate"})
        else:blocked.append((q,"sparse"))
    # Retain all eligible diverse prompts, capped at 40 new questions (50 total).
    byid={q["id"]:q for q in build_catalog(ROOT/"data")["questions"]}
    with (ROOT/"docs/planning/india-global-inventory.csv").open(encoding="utf8",newline="") as f:
        existing=[dict(byid[r["question_id"]],preview_status="existing_unmodified") for r in csv.DictReader(f) if r["theme"]=="music" and r["proposed_pool"]=="india"]
    return {"questions":existing+sorted(drafts,key=lambda q:q["id"])[:40],"blocked":blocked}

def diagnose(c):
    m=AnswerMatcher(c);checks=correct=negatives=false=0
    for q in c["questions"]:
        if q["preview_status"]!="new_candidate":continue
        for a in q["answers"]:
            for label in [a["name"]]+[v["text"] for v in a["aliases"]]:
                r=m.validate(q["id"],label);checks+=1;correct+=r["status"]=="accepted" and r["answer"]["id"]==a["id"]
        for label in ("United States of America","Jupiter the planet","Blue whale"):
            negatives+=1;false+=m.validate(q["id"],label)["status"]=="accepted"
    return {"known_label_checks":checks,"correct_identity_matches":correct,"negative_controls":negatives,"false_accepts":false,"blocked_records":len(c["blocked"])}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--summary",action="store_true");p.add_argument("--list",action="store_true");p.add_argument("--count",type=int,default=7);p.add_argument("--seed",type=int);p.add_argument("--question");p.add_argument("--shadow-out",type=Path);a=p.parse_args()
    c=review_catalog()
    if not 1<=a.count<=len(c["questions"]):p.error("Invalid question count")
    if a.summary:print(json.dumps(dict(**summary(c),**diagnose(c)),indent=2));return
    if a.list:
        for q in c["questions"]:print(q["id"],len(q["answers"]),q["prompt"],sep="\t")
        return
    if a.shadow_out:print(json.dumps(build_shadow(a.shadow_out,drafts=[q for q in c["questions"] if q["preview_status"]=="new_candidate"]),indent=2));return
    play(c,a.count,a.seed,a.question,title="INDIA MUSIC REVIEW")
if __name__=="__main__":main()
