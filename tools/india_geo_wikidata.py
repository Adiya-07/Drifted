"""Verify selected, editorially scoped Wikidata beach identity facts."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from tools.india_source_collect import get_json,WB, QID,sha
from engine.catalog import normalize
# Selected named beaches from bounded P31=beach/P17=India query. Overlaps with the
# GeoNames beach snapshot (Baga, Marina, etc.) and ambiguous duplicate names omitted.
BEACH_IDS=(
 "Q105636989","Q65057336","Q106837269","Q107503405","Q112717812","Q113529184",
 "Q113529106","Q113676677","Q76825848","Q114696612","Q115907348","Q117512273",
 "Q124657446","Q87086043","Q125764090","Q125862054","Q126727029","Q127227396",
 "Q132189910","Q132248222","Q132675321","Q10957902","Q96323956","Q7515844",
 "Q142642346","Q1703689","Q12062240","Q12070554","Q2048357","Q2877673",
 "Q384565","Q3525242","Q3553247","Q17075547","Q18110004","Q18126496",
 "Q18355921","Q18395089","Q18395666","Q18395927","Q4696142","Q4701731",
 "Q19833887","Q19899326","Q5073350","Q5088455","Q5516915","Q6428827",
 "Q6754857","Q6778535","Q24887652","Q6958471","Q24945329","Q24946146",
 "Q24946147","Q24946142","Q24946384","Q24950035","Q24952226","Q25346007",
 "Q25346136","Q7261228","Q7288804","Q7547588","Q7647409")
def claims(entity,prop,target):
    ids=[]
    for c in entity.get("claims",{}).get(prop,[]):
        val=c.get("mainsnak",{}).get("datavalue",{}).get("value",{})
        if c.get("rank")!="deprecated" and isinstance(val,dict) and val.get("id")==target and c.get("id"):
            ids.append(c["id"])
    return sorted(ids)
def records(ids,fetch=get_json):
    rows=[]
    digests=[]
    for offset in range(0,len(ids),15):
        batch=ids[offset:offset+15]
        body,digest=fetch(WB,{"action":"wbgetentities","ids":"|".join(batch),"props":"labels|claims|aliases",
                             "languages":"en|hi|ta|te|ml|kn|or|bn|mr|gu","format":"json"})
        digests.append(digest)
        for qid in batch:
            e=body.get("entities",{}).get(qid,{})
            name=e.get("labels",{}).get("en",{}).get("value","")
            type_ids=claims(e,"P31","Q40080");country_ids=claims(e,"P17","Q668")
            if e.get("id")!=qid or not normalize(name) or not type_ids or not country_ids:continue
            # Select explicitly supplied labels; native labels and alternate candidates
            # are records for later editorial review, not automatic answer aliases.
            rows.append({"question_id":"india-beaches","entity_id":"wd:"+qid,"canonical":name,
                         "source_url":"https://www.wikidata.org/wiki/"+qid,"source_license":"CC0",
                         "type":"Q40080","country":"Q668","type_statement_ids":type_ids,
                         "country_statement_ids":country_ids,
                         "labels":{lang:v["value"] for lang,v in e.get("labels",{}).items() if v.get("value")},
                         "aliases_en":[x["value"] for x in e.get("aliases",{}).get("en",[]) if x.get("value")],
                         "review_status":"source_checked_candidate"})
    return rows,digests

def write(path,rows,digests):
    if path.exists():raise FileExistsError("Choose a fresh output file")
    path.parent.mkdir(parents=True,exist_ok=True)
    payload="".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows).encode()
    path.write_bytes(payload)
    path.with_suffix(".summary.json").write_text(json.dumps({"source":"Wikidata structured data CC0",
       "source_url":"https://www.wikidata.org/wiki/Wikidata:Licensing","records":len(rows),
       "query_selection":"Named beach candidates from P31=Q40080 and P17=Q668; explicitly selected IDs",
       "requested":len(BEACH_IDS),"wbgetentities_response_hashes":digests,"sha256":sha(payload)},indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();write(a.out,*records(BEACH_IDS))
