"""Validate World Culture evidence and build a separate unranked review catalog."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import re
from engine.catalog import build_catalog, normalize
from engine import pools, practice, daily
from engine.match import AnswerMatcher
from tools.global_culture_collect import ROOT, OUT, SELECTED, SPECS, WD, QID, query_for, expansion_query, sha
from tools.india_food_shadow import build_shadow
from tools import culture_sources

GENERIC = {normalize(x) for x in ("unknown","unnamed","not applicable","none","name","religion","script",
    "language","language family","festival","dance","clothing","garment","craft","art","art movement",
    "painting","sculpture","museum","architecture","castle","palace","cathedral","mosque","temple",
    "archaeological site","monument","deity","god","goddess","myth","mythical creature","religious text",
    "literary genre","fairy tale","epic","poem","poetry","theatre","play","person","actor","artist",
    "writer","painter","sculptor","playwright","book","holiday","style","genre","title","work")}
HOLD = {
    "architecture": {"Q42934","Q134147","Q10857409","Q189458"}, # visual art, not architectural style
    "art-movements":{"Q35874","Q128758","Q37484","Q6010"}, # humor, genre, poem, rapping
    "mosques":{"Q172077","Q193163"}, # shrine and hilltop, not named mosque buildings
    "language-families":{"Q9168","Q9129","Q8748"}, # individual languages, not family labels
    "festivals":{"Q206883"}, # social gathering, not a recurring named celebration
    "literary-genres":{"Q34178"}, # academic discipline, not itself a literary genre
    "mythical-creatures":{"Q5011","Q490838","Q161936","Q756990"}, # deity, angel, personification, symbol
    "buddhist-temples":{"Q71229"}, # palace; do not accept blanket palace as temple
    "painters":{"Q207"}, # George W. Bush: tangential occupation claim
    "monuments":{"Q41150","Q216185","Q460889"}, # route, neighbourhood, museum
}
# The data is pre-release and these high-risk classes get additional semantic
# screens. Verified individual editorial repairs may override a screen,
# but never a known exclusion or name collision.
DESC_RULES={
    "language-families":r"family|group of languages|language group|subfamily|branch|languages|dialect",
    "architecture":r"architect|building style|style of building|design style",
    "art-movements":r"(?:art|artistic|cultural|aesthetic|visual).*(?:movement|style|school|group)|(?:movement|style|school|group).*(?:art|artistic|cultural|aesthetic|visual)",
    "mythical-creatures":r"creature|monster|legendary animal|mythological (?:animal|bird|horse|boar|beast|serpent)|mythical (?:animal|bird|horse|boar|beast|serpent)|folkloric|cryptid|dragon|demon",
    "painting-genres":r"painting|art genre|artistic genre|genre of art|style of art|depiction|figurative art",
}
DESC_EXTRAS={
    "architecture":{"Q37853","Q34636","Q124354","Q122960","Q173436","Q176483"},
    "art-movements":{"Q4692","Q37068","Q37853","Q39427","Q878985","Q47783","Q6034","Q46825","Q80113"},
}
CANONICAL={"Q10259":"Holi","Q19814":"Romance languages"}
DIGEST = re.compile(r"[a-f0-9]{64}\Z")

def valid_name(v):
    return (isinstance(v,str) and 1<=len(v)<=120 and len(normalize(v))>=2
            and normalize(v) not in GENERIC and not re.match(r"^(?:list of|category:|template:|wikimedia|unknown)\b",v,re.I)
            and not QID.fullmatch(v) and "�" not in v)

def eligible(key,row):
    i,n,aliases,desc=row[:4]
    if i in HOLD.get(key,set()) or not valid_name(n):return False
    low=desc.casefold()
    if re.search(r"wikimedia (?:list|category|disambiguation)|family name|given name|scholarly article|scientific article|podcast episode|erotica|pornograph",low):return False
    if key in DESC_RULES and i not in DESC_EXTRAS.get(key,set()) and not re.search(DESC_RULES[key],low):return False
    if key=="language-families" and re.search(r"\ban? (?:indigenous |ancient |extinct )?language\b",low) and not re.search("family|group|branch",low):return False
    if key in ("fairy-tales","epics") and re.search(r"film|television|video game|opera|ballet|song|album|recording|painting|comic book",low) and not re.search(r"^(?:a |an )?(?:fairy tale|epic poem|sanskrit epic|literary work)",low):return False
    if key=="religious-holidays" and ("olympic games" in low or "olympic games" in n.casefold()):return False
    if key=="mosques" and not re.search(r"mosque|masjid|mosquée|camii|mescit",n+" "+desc,re.I):return False
    return True

def near_alias(name,a):
    if not valid_name(a):return False
    left,right=normalize(name),normalize(a)
    if left==right or len(right)<3:return False
    # Do not guess unrelated names, surname-only person aliases, translation
    # labels or abbreviations; explicit editorial variants are separate.
    return SequenceMatcher(None,left,right,autojunk=False).ratio()>=.72

def build_question(key,rows,verified,explicit,quarantine):
    groups=defaultdict(list)
    for row in rows:
        i,name,aliases,desc=row[:4]
        if not QID.fullmatch(i):raise ValueError("Bad entity ID")
        if i in HOLD.get(key,set()) or (not eligible(key,row) and i not in verified):
            quarantine["out_of_scope_or_unclear_name"]+=1;continue
        name=CANONICAL.get(i,name)
        if not valid_name(name):
            quarantine["invalid_canonical"]+=1;continue
        groups[normalize(name)].append((i,name,aliases,desc))
    # Same normalized title may describe distinct real entities. The game
    # awards the named spelling once, while source records remain distinct.
    candidates={};owners=defaultdict(set)
    for norm,records in groups.items():
        canonical=records[0][1];vals={canonical}
        for i,n,aliases,desc in records:
            vals.update(a for a in aliases if near_alias(n,a))
            vals.update(explicit.get(i,[]))
        vals={v for v in vals if valid_name(v)}
        for v in vals:owners[normalize(v)].add(norm)
        candidates[norm]=(canonical,vals,records)
    answers=[]
    for norm,(canonical,vals,records) in sorted(candidates.items()):
        aliases=[];seen=set()
        for a in sorted(vals):
            k=normalize(a)
            if k==norm or k in seen:continue
            if owners[k]!={norm} or k in candidates:
                quarantine["colliding_alias"]+=1;continue
            seen.add(k);aliases.append({"text":a,"basis":"reviewed"})
        answers.append({"id":"global-culture-"+key+"-"+hashlib.sha256(norm.encode()).hexdigest()[:18],
                        "name":canonical,"aliases":aliases,
                        "source_ids":["https://www.wikidata.org/wiki/"+i for i,*_ in records]})
    if len(answers)<15:raise ValueError(f"Insufficient starter answers: {key}: {len(answers)}")
    s=SPECS[key]
    return {"id":"global-culture-"+key,"prompt":s["prompt"],"category":"culture","accepted_scope":s["scope"]+
            " Specific separately documented examples are included when the source class is incomplete.",
            "answers":answers,"suffixes":[],"preview_status":"new_candidate"}

def read_pack(path=OUT):
    path=Path(path);m=json.loads((path/"manifest.json").read_text(encoding="utf8"))
    if m["schema"]!="global-culture-candidates-v1" or m["licence"]!="CC0" or m["source"]!=WD or m["activation"] is not False or m["exhaustive"] is not False:raise ValueError("Invalid pack")
    if set(m["files"])!={k+".json" for k in SELECTED}:raise ValueError("Unexpected question files")
    label_ids=set()
    for batch in m["label_batches"]:
        ids=batch["ids"]
        if not DIGEST.fullmatch(batch["response_sha256"]) or len(ids)>50 or len(ids)!=len(set(ids)) or any(not QID.fullmatch(i) for i in ids):
            raise ValueError("Invalid label batch")
        label_ids.update(ids)
    drafts=[];counts=Counter();source_rows=0;repaired=0;expanded=0
    for key in SELECTED:
        name=key+".json";meta=m["files"][name];blob=(path/name).read_bytes()
        if sha(blob)!=meta["sha256"]:raise ValueError("Source file digest mismatch")
        d=json.loads(blob)
        if d["query"]["query"]!=query_for(key) or not DIGEST.fullmatch(d["query"]["response_sha256"]):raise ValueError("Source query mismatch")
        rows=d["source_rows"];root=d["root"]
        if root and (root["label"]!=SPECS[key]["root_label"] or not DIGEST.fullmatch(root["response_sha256"])):raise ValueError("Source root mismatch")
        if len(rows)!=meta["rows"] or len(rows)!=d["query"]["returned"] or len({r[0] for r in rows})!=len(rows):raise ValueError("Source row mismatch")
        if sha("|".join(r[0] for r in rows).encode())!=d["query_ids_sha256"]:raise ValueError("Source result ID mismatch")
        if any(len(r)!=4 or not QID.fullmatch(r[0]) or r[0] not in label_ids for r in rows):raise ValueError("Malformed source row")
        source_rows+=len(rows)
        byid={r[0]:r for r in rows}
        extension=d.get("expansion")
        if extension:
            e=extension["query"];extra=extension["rows"]
            if e["query"]!=expansion_query(key) or not DIGEST.fullmatch(e["response_sha256"]) or e["returned"]!=len(extra) or sha("|".join(r[0] for r in extra).encode())!=extension["ids_sha256"]:raise ValueError("Expansion provenance mismatch")
            if any(len(r)!=4 or not QID.fullmatch(r[0]) or r[0] not in label_ids for r in extra) or len({r[0] for r in extra})!=len(extra):raise ValueError("Malformed expansion rows")
            expanded+=sum(r[0] not in byid for r in extra)
            byid.update({r[0]:r for r in extra})
        verified=set()
        for fix in d["repairs"]:
            i,n,aliases,desc=fix["row"]
            if i in verified or not DIGEST.fullmatch(fix["response_sha256"]) or not fix["claims"] or not fix["raw_inputs"]:raise ValueError("Repair lacks evidence")
            verified.add(i);byid[i]=fix["row"];repaired+=1
        explicit=d["editorial_aliases"]
        if set(explicit)-set(byid):raise ValueError("Unknown alias identity")
        drafts.append(build_question(key,list(byid.values()),verified,explicit,counts))
    return drafts,{"source_rows":source_rows,"repair_memberships":repaired,"new_expansion_rows":expanded,"quarantined":dict(counts)}

def diagnostics(drafts):
    matcher=AnswerMatcher({"questions":drafts})
    report={}
    for fixture in ("editorial","fresh","holdout"):
        cases=json.loads((ROOT/"tests/fixtures"/("global_culture_"+fixture+".json")).read_text(encoding="utf8"))
        total=accepted=0;misses=[]
        for q in drafts:
            key=q["id"].removeprefix("global-culture-")
            vals=cases[key][0] if fixture=="editorial" else cases[key] if fixture=="fresh" else [cases[key]]
            for raw in vals:
                total+=1
                status=matcher.validate(q["id"],raw)["status"]
                if status=="accepted":accepted+=1
                else:misses.append({"question":key,"raw":raw,"status":status})
        report[fixture]={"accepted":accepted,"total":total,"not_directly_accepted":misses,
                         "repaired_regression":fixture!="holdout"}
    return report

def run(out,base=ROOT/"data"):
    drafts,ledger=read_pack()
    original_diagnostics=diagnostics(drafts)
    supplementary=culture_sources.merge(drafts,culture_sources.read_pack())
    baseline=build_catalog(base);mapping=pools.load(base,baseline)
    existing=[q for q in pools.select(baseline["questions"],"global",mapping) if practice.theme_for(q)=="culture"]
    if existing:raise ValueError("Global Culture inventory changed; re-audit")
    report=build_shadow(out,base,drafts=drafts,source_prefix="global-culture",pool="global",source_metadata_for=culture_sources.source_metadata)
    catalog=build_catalog(Path(out)/"data");mapping=pools.load(Path(out)/"data",catalog)
    actual=[q for q in pools.select(catalog["questions"],"global",mapping) if practice.theme_for(q)=="culture"]
    if len(actual)!=40:raise ValueError("Unexpected World Culture bank size")
    if daily.default_questions(baseline,daily.COMMON_DAILY_START)!=daily.default_questions(catalog,daily.COMMON_DAILY_START):raise ValueError("Ranked schedule changed")
    result={**report,**ledger,"world_culture_questions":len(actual),"active_import":False,"source_merge":supplementary,
            "baseline_diagnostics":original_diagnostics,"diagnostics":diagnostics(drafts)}
    (Path(out)/"world-culture-review.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",required=True,type=Path);p.add_argument("--base",type=Path,default=ROOT/"data");a=p.parse_args()
    print(json.dumps(run(a.out,a.base),indent=2))
if __name__=="__main__":main()
