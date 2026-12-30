"""Isolated regional-food review banks; no changes to active catalog or scores."""
from __future__ import annotations
import csv
import hashlib
import json
from pathlib import Path
from collections import defaultdict
from urllib.parse import urlparse

from engine.catalog import normalize
from tools.india_food_alias_preview import load_aliases
from engine.match import AnswerMatcher

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "docs" / "planning" / "food-regional-preview.csv"
REGIONS = {"india-punjab-food":"Punjabi", "india-bengal-food":"Bengali",
           "india-maharashtra-food":"Maharashtrian", "india-odisha-food":"Odia",
           "india-gujarat-food":"Gujarati", "india-goa-food":"Goan",
           "india-karnataka-food":"Karnataka’s", "india-bihar-food":"Bihari",
           "india-kashmir-food":"Kashmiri", "india-rajasthan-food":"Rajasthani",
           "india-assam-food":"Assamese", "india-tamil-food":"Tamil",
           "india-kerala-food":"Kerala’s", "india-telangana-food":"Telangana’s",
           "india-himachal-food":"Himachali"}


def build_preview(path=LEDGER, specs=None, allowed_hosts=None):
    specs = specs if specs is not None else {
        qid: (f"Name a dish associated with {region} cuisine.",
              "Prepared dish documented in the Indian regional cuisine, not exclusive origin. No beverages, raw ingredients, or generic meal platters.")
        for qid, region in REGIONS.items()
    }
    allowed_hosts = allowed_hosts if allowed_hosts is not None else {
        "www.incredibleindia.gov.in","www.prod.incredibleindia.gov.in","wbtourism.gov.in",
        "gujarattourism.com","karnatakatourism.org","tourism.bihar.gov.in","pbdindia.gov.in"}
    native = {k:v for k,v in load_aliases().items() if k[0] in specs} if path == LEDGER else {}
    questions = defaultdict(list)
    keys = defaultdict(dict)
    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            qid, name = row["question_id"], row["canonical"]
            if (qid not in specs or not normalize(name) or row["review_status"]!="source_checked_candidate"
                    or not row["locator"] or urlparse(row["source_url"]).scheme!="https"
                    or urlparse(row["source_url"]).hostname not in allowed_hosts):
                raise ValueError("Invalid region candidate")
            aid = "preview-"+hashlib.sha256((qid+"\0"+normalize(name)).encode()).hexdigest()[:16]
            aliases = [a.strip() for a in row["alias_candidates"].split("|") if a.strip()]
            aliases += native.pop((qid,normalize(name)), [])
            if any(a["id"]==aid for a in questions[qid]):
                raise ValueError("Repeated canonical identity")
            for v in [name,*aliases]:
                k=normalize(v)
                if not k or (k in keys[qid] and keys[qid][k]!=aid):
                    raise ValueError(f"Conflicting regional candidate {qid}/{v}")
                keys[qid][k]=aid
            questions[qid].append({"id":aid,"name":name,"source_ids":[row["source_url"]],
                                    "aliases":[{"text":a,"basis":"reviewed"} for a in aliases]})
    if native:
        raise ValueError("Unmapped native regional-food label")
    if set(questions)!=set(specs):
        raise ValueError("Missing region candidate bank")
    return {"questions":[{"id":qid,"prompt":specs[qid][0],
                           "accepted_scope":specs[qid][1],
                           "suffixes":[],"answers":questions[qid]} for qid in sorted(questions)]}


def check_preview(catalog):
    matcher=AnswerMatcher(catalog)
    negatives=["Cement","Table","Salt","Raw rice","Cooking oil","Screwdriver","Ice cubes","Hot water","Gasoline","Raw sugar"]
    reports=[]
    for q in catalog["questions"]:
        qid=q["id"]
        labels=[(a["id"],text) for a in q["answers"] for text in [a["name"]]+[v["text"] for v in a["aliases"]]]
        direct=0
        for aid,text in labels:
            v=matcher.validate(qid,text)
            direct+=v["status"]=="accepted" and v["answer"]["id"]==aid
        false_accepts=[n for n in negatives if matcher.validate(qid,n)["status"]=="accepted"]
        reports.append({"question_id":qid,"candidate_entities":len(q["answers"]),
                        "known_input_regressions":len(labels),"direct_identity_matches":direct,
                        "obvious_negative_controls":len(negatives),"false_accepts":false_accepts})
    return {"active_import":False,"questions":reports,
            "note":"Source-checked draft banks and candidate aliases; these tests are regressions, not proof of complete coverage."}


if __name__=="__main__":
    print(json.dumps(check_preview(build_preview()),indent=2))
