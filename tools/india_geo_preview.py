"""Isolated India geography review banks, built from checked source records."""
from __future__ import annotations
import csv
import hashlib
import json
from pathlib import Path
from collections import defaultdict
from urllib.parse import urlparse

from engine.catalog import build_catalog,normalize
from tools.india_geo_collect import ROOT,OUT,SPECS,sha_bytes
from tools.india_geography_preview import build_drafts as curated_drafts

# South India is part of the new national scope. Reuse actual existing accepted
# label evidence without touching the existing question or its fingerprint.
BASELINES={"india-lakes":"p42-south-lakes","india-waterfalls":"p42-south-waterfalls",
           "india-airports":"p42-south-airports","india-districts":"p4-south-districts"}
GENERIC={"india-dams":{"dam","india","bushidamindia"},"india-canals":{"branchcanal"},
         "india-bays-gulfs":{"bay","gulf","hudsonbay"},"india-beaches":{"kovalambeach"},"india-mountains":{"mountain","peak"}}
# Avoid awarding both alternative names for the same plateau. The names are
# provisionally grouped by editorial geography judgment and still need review.
DUPLICATE_NAMES={"india-plateaus":{"meghalayaplateau":"Shillong Plateau"}}
# Cross-source spelling/identity equivalence checked as an explicit editorial
# decision, never generic fuzzy merge. Keep the originally sourced names.
EQUIVALENTS={
 "india-beaches":{"edwardelliotsbeach":"Elliot's Beach","girgaumchowpatty":"Chowpatty beach"},
 "india-mountain-ranges":{"vindhyachalrange":"Vindhya Range"},
 "india-caves":{"borracaves":"Borra Cave"},
 "india-waterfalls":{"jogfallsgersoppa":"Jog Falls"},
 "india-dams":{"nagarjunasagardam":"Nagarjuna Sagar Dam"},
 "india-railway-stations":{"mangaluru junctionrailwaystation".replace(" ",""):"Mangalore Junction Railway Station","mangalorejunction":"Mangalore Junction Railway Station"},
}
OFFICIAL_HOSTS={"www.incredibleindia.gov.in","www.prod.incredibleindia.gov.in","odishatourism.gov.in","samagra.kite.kerala.gov.in","www.pib.gov.in","nr.indianrailways.gov.in","dmsouthwest.delhi.gov.in","shipmin.gov.in","trivandrum.gov.in","tourism.andamannicobar.gov.in","kumaon.gov.in","spmguttarakhand.uk.gov.in","www.dgll.gov.in","www.newdelhiairport.in","eatrightindia.gov.in"}

def keyset(labels):return {normalize(l) for l in labels if normalize(l)}
def read_csv(path):
    with path.open(newline="",encoding="utf-8") as f:return list(csv.DictReader(f))
def source(host_url,domain):
    u=urlparse(host_url);return u.scheme=="https" and u.hostname==domain
def _alias_list(row):return [a for a in row.get("alias_candidates","").split("|") if normalize(a)]

def read_packs(path):
    summary=json.loads((path/"summary.json").read_text())
    if summary["source_licence"]!="CC-BY-4.0":
        raise ValueError("Missing GeoNames attribution")
    for file,meta in summary["files"].items():
        if Path(file).name!=file:raise ValueError("Unsafe pack path")
        p=path/file
        if sha_bytes(p.read_bytes())!=meta["sha256"]:raise ValueError("GeoNames candidate checksum mismatch")
        rows=read_csv(p)
        if len(rows)!=meta["rows"]:raise ValueError("GeoNames row count mismatch")
        for r in rows:
            qid=r["question_id"]
            if (qid not in SPECS or r["feature_code"] not in SPECS[qid][2] or r["country_code"]!="IN"
                or not r["entity_id"].startswith("gn:") or not r["entity_id"][3:].isdecimal()
                or r["source_url"]!="https://www.geonames.org/"+r["entity_id"][3:]
                or r["source_license"]!="CC-BY-4.0" or r["review_status"]!="source_checked_candidate"
                or not normalize(r["canonical"]) or not r["locator"]):
                raise ValueError("Invalid GeoNames candidate")
            yield r

def build_preview(path=OUT, base=ROOT/"data"):
    catalog=build_catalog(base)
    banks={qid:{} for qid in SPECS}
    index={qid:{} for qid in SPECS}
    identity={qid:{} for qid in SPECS}
    skipped=[]
    def insert(qid,name,aliases,sources,entity="",status="source_checked_candidate"):
        if qid not in banks or status!="source_checked_candidate" or not normalize(name) or not sources:
            raise ValueError("Invalid Geography review record")
        original=name
        if normalize(name) in GENERIC.get(qid,set()):
            skipped.append((qid,name,"generic source label"));return
        # Explicit editorial equivalents retain one identity. Generic fuzzy
        # similarity is intentionally never used to accept/merge an answer.
        duplicate=DUPLICATE_NAMES.get(qid,{}).get(normalize(name)) or EQUIVALENTS.get(qid,{}).get(normalize(name))
        if duplicate:
            aliases=[original,*aliases];name=duplicate
        labels=[name,*aliases]
        # Keep a normalized uniqueness invariant while retaining original spellings.
        labels=list(dict.fromkeys(v.strip() for v in labels if normalize(v)))
        keys=keyset(labels)
        hits={index[qid][k] for k in keys if k in index[qid]}
        if entity and entity in identity[qid]:hits.add(identity[qid][entity])
        if len(hits)>1:
            skipped.append((qid,original,"multiple existing identity candidates"));return
        if hits:
            aid=next(iter(hits));a=banks[qid][aid]
        else:
            aid="geo-review-"+hashlib.sha256((qid+"\0"+(entity or normalize(name))).encode()).hexdigest()[:16]
            a={"id":aid,"name":name,"source_ids":[],"aliases":[]}
            banks[qid][aid]=a
        for label in labels:
            k=normalize(label)
            if k in index[qid] and index[qid][k]!=aid:raise ValueError("Geography alias collision")
            index[qid][k]=aid
            # Preserve exact spelling evidence, even if normalization is the same.
            if label!=a["name"] and label not in {x["text"] for x in a["aliases"]}:
                a["aliases"].append({"text":label,"basis":"reviewed"})
        a["source_ids"]=sorted(set(a["source_ids"])|set(sources))
        if entity:identity[qid][entity]=aid
    # Reconcile the earlier hand-curated eight-bank review into the wider
    # source-derived catalog. The old small preview remains reproducible,
    # but its IDs are never added a second time to the expanded shadow.
    for q in curated_drafts(catalog)["questions"]:
        qid="india-ports" if q["id"]=="india-seaports" else q["id"]
        for a in q["answers"]:
            if qid=="india-beaches" and normalize(a["name"])=="kovalambeach":continue
            aliases=[v["text"] for v in a["aliases"]]
            if qid=="india-ports":aliases=[v for v in aliases if any(k in v.casefold() for k in ("port","harbour","harbor")) or v.upper()=="JNPT"]
            if qid=="india-airports":aliases=[v for v in aliases if "airport" in v.casefold() or (len(v)==3 and v.isascii() and v.isupper() and v.isalpha())]
            insert(qid,a["name"],aliases,a["source_ids"],"curated:"+a["id"])
    for row in read_packs(path):
        insert(row["question_id"],row["canonical"],_alias_list(row),[row["source_url"]],row["entity_id"])
    supplemental=read_csv(path/"review-supplement.csv")
    for r in supplemental:
        u=urlparse(r["source_url"])
        if not r["locator"] or u.scheme!="https" or r["review_status"]!="source_checked_candidate":
            raise ValueError("Invalid supplement")
        if r["entity_id"]:
            if (not r["entity_id"].startswith("gn:") or r["source_url"]!="https://www.geonames.org/"+r["entity_id"][3:]
                    or r["source_license"]!="CC-BY-4.0"):raise ValueError("Invalid GeoNames enhancement")
        elif u.hostname not in OFFICIAL_HOSTS or r["source_license"]!="reference-only factual names":
            raise ValueError("Unregistered factual reference")
        insert(r["question_id"],r["canonical"],_alias_list(r),[r["source_url"]],r["entity_id"])
    wd_file=path/"wikidata-beaches.jsonl"
    meta=json.loads(wd_file.with_suffix(".summary.json").read_text())
    if sha_bytes(wd_file.read_bytes())!=meta["sha256"]:raise ValueError("Wikidata checksum mismatch")
    rows=[json.loads(line) for line in wd_file.read_text(encoding="utf-8").splitlines()]
    if len(rows)!=meta["records"]:raise ValueError("Wikidata row count mismatch")
    for r in rows:
        if (r["question_id"]!="india-beaches" or r["type"]!="Q40080" or r["country"]!="Q668"
            or not r["type_statement_ids"] or not r["country_statement_ids"] or
            r["source_license"]!="CC0" or r["source_url"]!="https://www.wikidata.org/wiki/"+r["entity_id"][3:]
            or r["canonical"]!=r["labels"].get("en")):raise ValueError("Unsupported Wikidata beach claim")
        # Only explicit English label. Unreviewed aliases remain in source pack.
        if "beach" not in r["canonical"].casefold():continue
        insert(r["question_id"],r["canonical"],[],[r["source_url"]],r["entity_id"])
    by_id={q["id"]:q for q in catalog["questions"]}
    for qid,base_id in BASELINES.items():
        for a in by_id[base_id]["answers"]:
            aliases=[v["text"] for v in a["aliases"] if v["basis"]=="reviewed"]
            if qid=="india-airports":
                # City-only strings are not accepted merely as airport names;
                # use explicit airport names and established three-letter codes.
                aliases=[v for v in aliases if "airport" in v.casefold() or (len(v)==3 and v.isascii() and v.isupper() and v.isalpha())]
            insert(qid,a["name"],aliases,[catalog["sources"][sid]["url"] for sid in a["source_ids"]],"baseline:"+a["id"])
    questions=[]
    for qid,(group,prompt,codes) in SPECS.items():
        answers=list(banks[qid].values())
        if len(answers)<12:raise ValueError("Insufficient geography candidates: "+qid)
        questions.append({"id":qid,"prompt":prompt,"accepted_scope":
                          "Named geographic features documented in India; source feature types "+", ".join(codes)+". "
                          "Cross-source labels and approved preview variants count once. No inference from a similar name or location alone. "
                          "Bounded review snapshot; existence/operating status and border issues remain subject to review.",
                          "suffixes":[],"category":"geography","answers":answers})
    return {"questions":questions,"skipped":skipped}

def summary(preview):
    return {"new_candidate_questions":len(preview["questions"]),
            "new_candidate_memberships":sum(len(q["answers"]) for q in preview["questions"]),
            "alias_candidates":sum(len(a["aliases"]) for q in preview["questions"] for a in q["answers"]),
            "skipped":len(preview["skipped"]),"ranked":False,"human_reviewed":False,
            "questions":{q["id"]:len(q["answers"]) for q in preview["questions"]}}

if __name__=="__main__":
    print(json.dumps(summary(build_preview()),indent=2))
