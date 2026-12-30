"""Validate and playtest the isolated Global Geography source bank."""
from __future__ import annotations
import argparse,csv,hashlib,json,re
from collections import Counter,defaultdict
from pathlib import Path
from engine.catalog import build_catalog,normalize
from engine import pools,practice,daily
from engine.match import AnswerMatcher
from tools.global_geo_collect import ROOT,OUT,FILES,sha
from tools.india_food_shadow import build_shadow

REFERENCES={"https://www.mfa.gov.lk/national-profile-and-geography","https://www.gov.za/south-africa-glance","https://whc.unesco.org/en/list/830/","https://en.hubei.gov.cn/news/newslist/202111/t20211101_3838507.shtml","https://www.wikidata.org/wiki/Q12837","https://www.wikidata.org/wiki/Q11769","https://www.wikidata.org/wiki/Q319288","https://www.wikidata.org/wiki/Q79883","https://www.wikidata.org/wiki/Q1046643","https://www.wikidata.org/wiki/Q185032","https://www.wikidata.org/wiki/Q36755","https://www.wikidata.org/wiki/Q209113","https://www.studyqueensland.qld.gov.au/why-queensland/destinations/sunshine-coast"}
FILE_RE=re.compile(r"([a-z0-9-]+)-\d{2}\.json")
NO_NAMES={"river","mountain","mount","island","lake","desert","bay","gulf","sea","plateau","plain","coast","strait","cape","reservoir","sound","channel","unknown","unnamed","none","null","not applicable","the","no name"}
def valid(v):
    return isinstance(v,str) and 1<=len(v)<=120 and normalize(v) not in NO_NAMES and len(normalize(v))>=2 and not re.fullmatch(r"Q\d+",v) and "�" not in v

def letters(key,v):
    s=v.casefold()
    return ("land" in s if key=="land-names" else s.startswith("s") if key=="s-names" else s.endswith("ia") if key=="ia-names" else True)
def load(path=OUT):
    path=Path(path); m=json.loads((path/"manifest.json").read_text(encoding="utf8"))
    if m["schema"]!="global-geography-candidates-v1" or m["activation"] is not False or m["exhaustive"] is not False:
        raise ValueError("Wrong source pack")
    if set(m["sources"])!=set(FILES):raise ValueError("Unexpected source files")
    for k,v in m["sources"].items():
        if v["url"]!=FILES[k] or not re.fullmatch("[a-f0-9]{64}",v["sha256"]):raise ValueError("Invalid source trace")
    qdata={}
    for name,meta in sorted(m["files"].items()):
        match=FILE_RE.fullmatch(name)
        if not match or match.group(1)!=meta["question"]:raise ValueError("Unsafe file ID")
        data=(path/name).read_bytes()
        if sha(data)!=meta["sha256"]:raise ValueError("Candidate digest mismatch")
        q=json.loads(data);key=meta["question"]
        if len(q["rows"])!=meta["rows"]:raise ValueError("Candidate row count mismatch")
        if key not in qdata:qdata[key]={"prompt":q["prompt"],"scope":q["scope"],"rows":[]}
        entry=qdata[key]
        if (entry["prompt"],entry["scope"])!=(q["prompt"],q["scope"]):raise ValueError("Inconsistent prompt metadata")
        entry["rows"].extend(q["rows"])
    drafts=[]; quarantined=Counter(); source_rows=0
    for key,q in qdata.items():
        # For a name-the-place game, identical common-name spellings for multiple
        # locations form one answer unit, not an assertion that the places
        # themselves are identical. Source rows and identifiers remain intact.
        groups=defaultdict(list)
        for rec in q["rows"]:
            if len(rec)!=5:raise ValueError("Malformed candidate")
            ident,name,aliases,source,record=rec;source_rows+=1
            if source not in set(FILES.values())|REFERENCES and not re.fullmatch(r"https://www\.geonames\.org/\d+",source):raise ValueError("Unapproved source")
            if not valid(name) or not letters(key,name):quarantined["invalid_name"]+=1;continue
            groups[normalize(name)].append(rec)
        # Natural Earth segments with the same mapped QID may have variant names.
        # Merge only within a question and when mapped identifiers are identical;
        # retain aliases subject to collision checks below.
        entity_keys=defaultdict(set)
        for name,records in groups.items():
            for ident,_,_,src,_ in records:
                if src.startswith("https://naturalearth.") and re.fullmatch(r"Q\d+",ident):
                    entity_keys[ident].add(name)
        for ident,names in entity_keys.items():
            if len(names)<=1:continue
            # If an earlier merge changed this key, do not infer a transitive
            # identity through a shared name with a different geographic QID.
            if not all(n in groups and {r[0] for r in groups[n] if re.fullmatch(r"Q\d+",r[0])}=={ident} for n in names):continue
            keep=min(names,key=lambda n:(-len(groups[n]),n))
            for n in names-{keep}:groups[keep].extend(groups.pop(n))
        owners=defaultdict(set);candidates={}
        for name,recs in groups.items():
            canonical=next(r[1] for r in recs if normalize(r[1])==name)
            vals={canonical}
            for _,label,aliases,_,_ in recs:
                vals.add(label);vals.update(a for a in aliases if valid(a) and letters(key,a))
            vals={v for v in vals if valid(v) and letters(key,v)}
            for v in vals:owners[normalize(v)].add(name)
            candidates[name]=(canonical,vals,sorted({r[3] for r in recs}))
        answers=[]
        for name,(canonical,vals,urls) in sorted(candidates.items()):
            # An alternative may never shadow another group's canonical.
            aliases=[]
            for v in sorted(vals):
                norm=normalize(v)
                if norm==name:continue
                if owners[norm]!={name} or norm in candidates:
                    quarantined["colliding_alias"]+=1;continue
                aliases.append({"text":v,"basis":"reviewed"})
            # Canonicals are always valid within this explicit prompt scope;
            # discard incoming aliases that collide rather than dropping valid names.
            answers.append({"id":"global-geo-"+key+"-"+hashlib.sha256(name.encode()).hexdigest()[:18],
                            "name":canonical,"aliases":aliases,"source_ids":urls})
        if len(answers)<8:raise ValueError(f"Sparse candidate bank: {key} ({len(answers)})")
        drafts.append({"id":"global-geo-"+key,"category":"geography","prompt":q["prompt"],"accepted_scope":q["scope"],
                       "suffixes":[],"answers":answers,"preview_status":"new_candidate"})
    if len(drafts)!=36:raise ValueError("Expected 36 candidate prompts")
    return drafts,{"source_rows":source_rows,"quarantine":dict(quarantined)}

def run(out,base=ROOT/"data"):
    drafts,ledger=load()
    baseline=build_catalog(base)
    mapping=pools.load(base,baseline)
    existing=[q for q in pools.select(baseline["questions"],"global",mapping) if practice.theme_for(q)=="geography"]
    if len(existing)!=4:raise ValueError("Baseline Global Geography inventory changed; re-audit")
    report=build_shadow(out,base,drafts=drafts,source_prefix="global-geo",pool="global")
    catalog=build_catalog(Path(out)/"data")
    mapping=pools.load(Path(out)/"data",catalog)
    actual=[q for q in pools.select(catalog["questions"],"global",mapping) if practice.theme_for(q)=="geography"]
    if len(actual)!=40:raise ValueError("Unexpected Global Geography inventory")
    ids={q["id"] for q in drafts}
    if ids & set(daily.default_questions(catalog,daily.COMMON_DAILY_START)):
        raise ValueError("Draft leaked into shared Daily Dive")
    result={**report,**ledger,"global_geography_questions":len(actual),"active_import":False}
    (Path(out)/"global-geography-review.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    return result
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--base",type=Path,default=ROOT/"data")
    a=p.parse_args();print(json.dumps(run(a.out,a.base),indent=2))
if __name__=="__main__":main()
