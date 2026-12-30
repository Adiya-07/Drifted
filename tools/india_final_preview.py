"""Offline Sports and Everyday Life review. Never activates ranked content."""
import argparse,csv,json,re
from pathlib import Path
from collections import defaultdict
from engine.catalog import build_catalog,normalize
from engine.match import AnswerMatcher
from tools.india_final_collect import ROOT,OUT,SPECS,query_for,sha
from tools.india_source_collect import QID
from tools.india_food_playtest import play,summary
from tools.india_food_shadow import build_shadow

TARGET={"sports":37,"lifestyle":36}
# Original source rows are retained; these are explicit editorial holds,
# not blanket rejection of similarly named Indian subsidiaries.
HOLDS={("india-lifestyle-publisher","Q746413"),("india-lifestyle-school","Q1795504"),
       ("india-lifestyle-mall","Q3631008"),("india-lifestyle-retail","Q1296860")}
ALIASES={
 ("india-sports-badminton","Q448360"):("P. V. Sindhu","PV Sindhu"),
 ("india-sports-hockey-occupation","Q381138"):("Dhyan Chand","Major Dhyan Chand"),
}
SUPPLEMENT=[
 ("infosys","Infosys",["Infosys Limited"],"https://www.infosys.com/investors/shareholder-services/faqs.html"),
 ("tcs","Tata Consultancy Services",["TCS"],"https://www.tcs.com/investor-relations/investor-faqs"),
 ("wipro","Wipro",["Wipro Limited"],"https://www.wipro.com/investors/faqs/"),
]
def review_catalog(theme,path=OUT):
    if theme not in TARGET:raise ValueError("Invalid theme")
    path=Path(path);m=json.loads((path/"summary.json").read_text(encoding="utf8"))
    if m["schema"]!="india-final-source-v1" or m["licence"]!="CC0" or m["source"]!="https://query.wikidata.org/sparql" or m["exhaustive"] is not False:raise ValueError("Invalid source pack")
    for q,meta in m["queries"].items():
        if meta["query"]!=query_for(q,m["limit"]) or not re.fullmatch("[a-f0-9]{64}",meta["response_sha256"]):raise ValueError("Source query mismatch")
    groups=defaultdict(dict)
    for name,meta in m["files"].items():
        if not re.fullmatch(r"review-\d+\.jsonl",name):raise ValueError("Invalid filename")
        data=(path/name).read_bytes()
        if sha(data)!=meta["sha256"]:raise ValueError("Checksum mismatch")
        rows=[json.loads(v) for v in data.decode("utf8").splitlines()]
        if len(rows)!=meta["rows"]:raise ValueError("Row count mismatch")
        for row in rows:
            q,i=row["question_id"],row["qid"]
            if q not in m["queries"] or not QID.fullmatch(i) or i in groups[q]:raise ValueError("Invalid identity")
            groups[q][i]=row
    drafts=[];blocked=[];prompts=set()
    def valid(s):return isinstance(s,str) and len(s)<=120 and bool(normalize(s))
    # Prefer the registered broad prompts in editorial order. Where a bank
    # lacks a credible minimum, keep the source records but do not count it.
    priority=["india-sports-hockey-occupation","india-sports-shooting-occupation",
              "india-lifestyle-automotive","india-lifestyle-pharmaceutical","india-lifestyle-restaurant-hq","india-lifestyle-food-industry"]
    ordered=sorted(SPECS,key=lambda k: (0,priority.index(k)) if k in priority else (1,list(SPECS).index(k)))
    for q in ordered:
        cat,prompt,_,scope=SPECS[q]
        if cat!=theme or q not in groups or prompt in prompts:continue
        entities=groups[q];owners=defaultdict(set)
        if len(entities)>m["queries"][q]["returned"]:raise ValueError("Unexpected membership count")
        for i,row in entities.items():
            for v in row["labels"].values():
                if valid(v):owners[normalize(v)].add(i)
        answers=[]
        for i,row in entities.items():
            if (q,i) in HOLDS:blocked.append((q,i));continue
            label=row["labels"].get("en","")
            if not valid(label) or owners[normalize(label)]!={i}:blocked.append((q,i));continue
            aliases={v for v in row["labels"].values() if valid(v) and normalize(v)!=normalize(label) and owners[normalize(v)]=={i}}
            for v in ALIASES.get((q,i),()):
                if owners[normalize(v)] <= {i}:aliases.add(v)
            answers.append({"id":f"final-review-{q}-{i.lower()}","name":label,"aliases":[{"text":v,"basis":"reviewed"} for v in sorted(aliases)],"source_ids":["https://www.wikidata.org/wiki/"+i]})
        if q=="india-lifestyle-software":
            prompt="Name a software or IT services company based in India."
            scope="Software or IT services company based in India; source claims plus separately checked company facts."
            for key,name,aliases,url in SUPPLEMENT:
                if owners[normalize(name)]:continue
                aliases=[v for v in aliases if not owners[normalize(v)] and normalize(v)!=normalize(name)]
                answers.append({"id":"final-review-india-software-"+key,"name":name,"aliases":[{"text":a,"basis":"reviewed"} for a in aliases],"source_ids":[url]})
        if len(answers)>=20:
            prompts.add(prompt);drafts.append({"id":q,"prompt":prompt,"category":theme,"accepted_scope":scope,"suffixes":[],"answers":answers,"preview_status":"new_candidate"})
        else:blocked.append((q,"sparse"))
    byid={q["id"]:q for q in build_catalog(ROOT/"data")["questions"]}
    with (ROOT/"docs/planning/india-global-inventory.csv").open(encoding="utf8",newline="") as f:
        existing=[dict(byid[r["question_id"]],preview_status="existing_unmodified") for r in csv.DictReader(f) if r["theme"]==theme and r["proposed_pool"]=="india"]
    return {"questions":existing+drafts[:TARGET[theme]],"blocked":blocked,"eligible_candidates":len(drafts)}

def diagnose(c):
    m=AnswerMatcher(c);n=correct=negative=false=0
    for q in c["questions"]:
        if q["preview_status"]!="new_candidate":continue
        for a in q["answers"]:
            for label in [a["name"]]+[v["text"] for v in a["aliases"]]:
                r=m.validate(q["id"],label);n+=1;correct+=r["status"]=="accepted" and r["answer"]["id"]==a["id"]
        for label in ("Planet Jupiter","Blue whale","The Pacific Ocean"):
            negative+=1;false+=m.validate(q["id"],label)["status"]=="accepted"
    return {"known_labels":n,"exact_identity":correct,"negative_controls":negative,"false_accepts":false,"blocked":len(c["blocked"]),"eligible_candidates":c["eligible_candidates"]}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("theme",choices=TARGET);p.add_argument("--summary",action="store_true");p.add_argument("--list",action="store_true");p.add_argument("--count",type=int,default=7);p.add_argument("--seed",type=int);p.add_argument("--question");p.add_argument("--shadow-out",type=Path);a=p.parse_args()
    c=review_catalog(a.theme)
    if not 1<=a.count<=len(c["questions"]):p.error("Invalid count")
    if a.summary:print(json.dumps(dict(**summary(c),**diagnose(c)),indent=2));return
    if a.list:
        for q in c["questions"]:print(q["id"],len(q["answers"]),q["prompt"],sep="\t")
        return
    if a.shadow_out:print(json.dumps(build_shadow(a.shadow_out,drafts=[q for q in c["questions"] if q["preview_status"]=="new_candidate"]),indent=2));return
    play(c,a.count,a.seed,a.question,title=("INDIA SPORTS REVIEW" if a.theme=="sports" else "INDIA EVERYDAY LIFE REVIEW"))
if __name__=="__main__":main()
