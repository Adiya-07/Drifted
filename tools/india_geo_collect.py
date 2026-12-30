"""Collect bounded, exact-feature India geography candidates from GeoNames CC BY 4.0.

Only staged review records: feature codes and country codes are source facts, not
authority over disputed borders, current operating status or complete coverage.
Raw country ZIP stays outside the repository.
"""
from __future__ import annotations
import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path
import re
import zipfile

from engine.catalog import normalize

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs"/"planning"/"geo-source-packs"
SOURCE="https://download.geonames.org/export/dump/IN.zip"
LICENCE="https://creativecommons.org/licenses/by/4.0/"
FEATURE_CODES="https://www.geonames.org/export/codes.html"
# Stable question IDs; no region-by-region district padding. One national district
# scope is intentionally distinct from the existing South Indian district pool.
SPECS={
    "india-mountains":("land","Name a mountain or mountain peak in India.",["T.MT","T.PK"]),
    "india-mountain-ranges":("land","Name a mountain or hill range in India.",["T.MTS","T.HLLS"]),
    "india-mountain-passes":("land","Name a mountain pass in India.",["T.PASS"]),
    "india-islands":("land","Name an island in India.",["T.ISL"]),
    "india-valleys":("land","Name a valley in India.",["T.VAL"]),
    "india-coastal-points":("land","Name a cape or coastal point in India.",["T.CAPE","T.PT"]),
    "india-beaches":("land","Name a beach in India.",["T.BCH"]),
    "india-caves":("land","Name a cave or cave complex in India.",["S.CAVE"]),
    "india-plateaus":("land","Name a plateau in India.",["T.PLAT"]),
    "india-lakes":("water","Name a lake in India.",["H.LK"]),
    "india-reservoirs":("water","Name a reservoir in India.",["H.RSV"]),
    "india-dams":("water","Name a dam in India.",["S.DAM"]),
    "india-waterfalls":("water","Name a waterfall in India.",["H.FLLS"]),
    "india-glaciers":("water","Name a glacier in India.",["H.GLCR"]),
    "india-canals":("water","Name a named canal in India.",["H.CNL"]),
    "india-bays-gulfs":("water","Name a bay or gulf on the Indian coast.",["H.BAY","H.GULF"]),
    "india-ports":("infrastructure","Name a port or harbour in India.",["L.PRT","H.HBR"]),
    "india-lighthouses":("infrastructure","Name a lighthouse in India.",["S.LTHSE"]),
    "india-bridges":("infrastructure","Name a bridge in India.",["S.BDG"]),
    "india-railway-stations":("infrastructure","Name a railway station in India.",["S.RSTN"]),
    "india-airports":("infrastructure","Name a civil airport in India.",["S.AIRP"]),
    "india-districts":("administrative","Name a district in India.",["A.ADM2"]),
}
FIELDS=["question_id","entity_id","canonical","alias_candidates","source_name","source_ascii",
        "feature_code","country_code","admin1_code","modified","source_url","source_license",
        "locator","review_status"]
# Records with unverified alternate strings don't automatically gain aliases.
# The ASCII representation is a field in the same GeoNames identity. The
# original source label is preserved even if ASCII is used for the display.
EXCLUDED=re.compile(r"\b(historical|abandoned|destroyed|disused|air force|airbase|military)\b",re.I)
DAM_EXCLUDED=re.compile(r"\b(barrage|weir|headworks|anicut|lock)\b",re.I)
STATION_NAME=re.compile(r"\b(railway station|railroad station|rail station|junction|railway junction|railroad junction)\b",re.I)
PORT_NAME=re.compile(r"\b(port|harbou?r)\b",re.I)
CANAL_EXCLUDED=re.compile(r"\b(drain|escape|aqueduct)\b",re.I)

def sha_bytes(data):return hashlib.sha256(data).hexdigest()

def candidate(line):
    values=line.rstrip("\n\r").split("\t")
    if len(values)!=19:raise ValueError("Invalid GeoNames TSV row")
    gid,name,ascii_name,alternates=values[:4]
    code=values[6]+"."+values[7]
    if not gid.isdecimal() or not normalize(name) or not normalize(ascii_name):
        return None
    if values[8]!="IN":return None
    qid=next((q for q,(_,_,codes) in SPECS.items() if code in codes),None)
    if qid is None:return None
    canonical=ascii_name
    if EXCLUDED.search(name) or EXCLUDED.search(ascii_name):return None
    if qid=="india-dams" and DAM_EXCLUDED.search(ascii_name):return None
    if qid=="india-canals" and (CANAL_EXCLUDED.search(ascii_name) or "canal" not in ascii_name.casefold()):return None
    if qid=="india-railway-stations" and not STATION_NAME.search(ascii_name):return None
    # Generic city-only or harbour-area labels must not act as station/port names.
    if qid=="india-ports" and not PORT_NAME.search(ascii_name):return None
    if qid=="india-airports" and "airport" not in ascii_name.casefold():return None
    aliases=[]
    if qid=="india-railway-stations":
        canonical=re.sub(r"\brailroad station\b","Railway Station",ascii_name,flags=re.I)
    for text in (name,ascii_name):
        if normalize(text)!=normalize(canonical) and normalize(text) not in {normalize(x) for x in aliases}:
            aliases.append(text)
    row={"question_id":qid,"entity_id":"gn:"+gid,"canonical":canonical,
         "alias_candidates":"|".join(aliases),"source_name":name,"source_ascii":ascii_name,
         "feature_code":code,"country_code":"IN","admin1_code":values[10],"modified":values[18],
         "source_url":"https://www.geonames.org/"+gid,"source_license":"CC-BY-4.0",
         "locator":"IN.txt GeoNames "+gid+"; "+code,"review_status":"source_checked_candidate"}
    return row,len([a for a in alternates.split(",") if a])

def collect(zip_path, limit=80):
    if type(limit) is not int or not 20<=limit<=200:raise ValueError("limit 20–200")
    grouped=collections.defaultdict(list)
    scan=collections.Counter()
    with zipfile.ZipFile(zip_path) as archive:
        if set(archive.namelist())!={"IN.txt","readme.txt"}:
            raise ValueError("Unexpected GeoNames archive contents")
        readme=archive.read("readme.txt").decode()
        if "Creative Commons Attribution 4.0 License" not in readme:
            raise ValueError("GeoNames licence absent")
        with archive.open("IN.txt") as entries:
            for raw in entries:
                scan["rows_scanned"]+=1
                entry=candidate(raw.decode("utf-8"))
                if entry:
                    row,alt_count=entry
                    grouped[row["question_id"]].append((row,alt_count))
    result=collections.defaultdict(list)
    counts={}
    for qid,(group,_,_) in SPECS.items():
        eligible=grouped[qid]
        # Distinct source IDs with same normalized labels are ambiguous. Omit all
        # unresolved collisions rather than awarding one arbitrary identity.
        key_to_ids=collections.defaultdict(set)
        for row,_ in eligible:
            for label in [row["canonical"],*row["alias_candidates"].split("|")]:
                if normalize(label):key_to_ids[normalize(label)].add(row["entity_id"])
        collided={q for key,ids in key_to_ids.items() if len(ids)>1 for q in ids}
        clean=[(r,n) for r,n in eligible if r["entity_id"] not in collided]
        # Source-name/alias richness is ONLY a bounded discovery ordering, not a
        # rarity metric. Reserve geographical diversity by round robin of states.
        clean.sort(key=lambda pair:(-pair[1],pair[0]["canonical"].casefold(),pair[0]["entity_id"]))
        states=collections.defaultdict(collections.deque)
        for row,_ in clean:states[row["admin1_code"]].append(row)
        picked=[]
        # Half prioritize frequently annotated source labels, half across regions.
        picked_ids=set()
        for row,_ in clean[:limit//2]:
            picked.append(row);picked_ids.add(row["entity_id"])
        while len(picked)<limit and any(states.values()):
            for code in sorted(states):
                queue=states[code]
                while queue and queue[0]["entity_id"] in picked_ids:queue.popleft()
                if queue and len(picked)<limit:
                    row=queue.popleft();picked.append(row);picked_ids.add(row["entity_id"])
        result[group].extend(sorted(picked,key=lambda r:r["canonical"].casefold()))
        counts[qid]={"eligible_after_scope_filters":len(eligible),"excluded_collision_entities":len(collided),
                     "candidate_memberships":len(picked),"bounded":len(clean)>len(picked)}
    summary={"schema_version":"geonames-india-preview-v1","source_url":SOURCE,
             "source_licence":"CC-BY-4.0","licence_url":LICENCE,
             "attribution":"GeoNames, https://www.geonames.org/ (names and feature codes, filtered and formatted by Drifted)",
             "feature_code_specification":FEATURE_CODES,"source_file_sha256":sha_bytes(Path(zip_path).read_bytes()),
             "rows_scanned":scan["rows_scanned"],"limit_per_question":limit,"questions":counts,
             "note":"Candidate-only geographic names; source coverage, operating status, political boundaries and aliases require review. Source alternate-name count is a discovery ordering, never a rarity metric."}
    return result,summary

def write(out,groups,summary):
    out=Path(out)
    if out.exists():raise FileExistsError("Choose a fresh output directory")
    live=ROOT/"data"
    if out.resolve()==live.resolve() or live.resolve() in out.resolve().parents:
        raise ValueError("Do not write to live data")
    out.mkdir(parents=True)
    summary["files"]={}
    for group,rows in sorted(groups.items()):
        path=out/(group+".csv")
        with path.open("w",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=FIELDS,lineterminator="\n");w.writeheader();w.writerows(rows)
        summary["files"][path.name]={"rows":len(rows),"sha256":sha_bytes(path.read_bytes())}
    (out/"summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return summary

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--zip",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--limit",type=int,default=80)
    args=p.parse_args()
    print(json.dumps(write(args.out,*collect(args.zip,args.limit)),indent=2))
