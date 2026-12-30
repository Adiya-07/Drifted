"""Bounded, auditable Wikidata World Culture collection; no live catalog writes."""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import re
from tools.india_source_collect import WD, WB, QID, ENTITY_URI, get_json, sha, now, clean

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/planning/global-culture"
# Exact instance/subclass and occupation claims. No inferred membership from
# unrelated labels. A broad type may be present as either P31 or P279.
SPECS = {}
def add(key, prompt, root, root_label, prop="P31", cap=160):
    SPECS[key] = {"prompt":prompt, "root":root, "root_label":root_label,
                  "property":prop, "limit":cap,
                  "scope":"Named examples with an explicit Wikidata "+("occupation" if prop=="P106" else "instance or subclass" if prop=="type" else "instance")+" claim; incomplete candidate set, not a restriction to one country."}
for values in [
    ("scripts","Name a writing system or script.","Q8192","writing system","type"),
    ("language-families","Name a language family.","Q25295","language family","P31"),
    ("sign-languages","Name a sign language.","Q34228","sign language","type"),
    ("constructed-languages","Name a constructed human or fictional language.","Q33215","constructed language","type"),
    ("festivals","Name a recurring cultural festival or celebration.","Q132241","festival","P31"),
    ("holidays","Name a public holiday.","Q1197685","public holiday","P31"),
    ("folk-dances","Name a traditional folk dance.","Q201022","folk dance","type"),
    ("ballroom-dances","Name a ballroom or social partner dance.","Q1085001","ballroom dance","type"),
    ("costumes","Name a traditional costume or garment.","Q3172759","traditional costume","type"),
    ("headwear","Name a type of traditional or ceremonial headwear.","Q14952","headgear","type"),
    ("textile-patterns","Name a textile pattern.","Q64092658","textile pattern","type"),
    ("crafts","Name a traditional handicraft or craft technique.","Q877729","handicraft","type"),
    ("art-movements","Name an art movement.","Q968159","art movement","type"),
    ("painting-genres","Name a genre of painting.","Q16743958","genre of painting","P31"),
    ("painters","Name a painter.","Q1028181","painter","P106",240),
    ("paintings","Name a named painting.","Q3305213","painting","P31",240),
    ("sculptures","Name a named sculpture, statue or group of sculptures.","Q860861","sculpture","P31",240),
    ("art-museums","Name an art museum.","Q207694","art museum","P31"),
    ("architecture","Name an architectural style.","Q32880","architectural style","type"),
    ("castles","Name a castle.","Q23413","castle","P31",240),
    ("palaces","Name a palace.","Q16560","palace","P31",240),
    ("cathedrals","Name a cathedral.","Q2977","cathedral","P31",240),
    ("mosques","Name a mosque.","Q32815","mosque","P31",240),
    ("synagogues","Name a synagogue.","Q34627","synagogue","P31"),
    ("buddhist-temples","Name a Buddhist temple.","Q5393308","Buddhist temple","P31"),
    ("archaeology","Name an archaeological site.","Q839954","archaeological site","P31"),
    ("ancient-cities","Name an ancient city.","Q15661340","ancient city","P31"),
    ("amphitheatres","Name a named amphitheatre.","Q54831","amphitheatre","P31"),
    ("religions","Name a religion.","Q9174","religion","P31"),
    ("greek-myth","Name a figure from Greek mythology.","Q22988604","mythological Greek character","P31"),
    ("norse-myth","Name a Norse deity.","Q16513881","Norse deity","P31"),
    ("mythical-creatures","Name a mythical creature.","Q2239243","mythical creature","P31"),
    ("literary-genres","Name a literary genre.","Q223393","literary genre","type"),
    ("fairy-tales","Name a fairy tale.","Q699","fairy tale","P31"),
    ("epics","Name an epic poem.","Q37484","epic poem","P31"),
    ("poetry","Name a form of poetry.","Q89522629","poetic form","type"),
    ("playwrights","Name a playwright.","Q214917","playwright","P106",240),
    ("detectives","Name a fictional detective.","Q3656924","fictional detective","P31"),
    ("theatre-genres","Name a theatrical genre.","Q7777573","theatrical genre","type"),
    ("plays","Name a stage play.","Q25379","play","P31",240),
    ("monuments","Name a named monument.","Q4989906","monument","P31"),
    ("murals","Name a named mural.","Q219423","mural","P31"),
    ("traditional-games","Name a traditional game.","Q676977","traditional game","type"),
    ("religious-holidays","Name a religious holiday or festival.","Q375011","religious holiday","type"),
    ("religious-texts","Name a religious text.","Q179461","religious text","type"),
    ("art-techniques","Name a visual art technique.","Q11177771","artistic technique","type"),
    ("sculptors","Name a sculptor.","Q1281618","sculptor","P106",240),
    ("operas","Name an opera.","Q1344","opera","P31"),
    ("embroidery","Name a type of embroidery.","Q18281","embroidery","type"),
    ("mythologies","Name a named cultural mythology.","Q9134","mythology","P31"),
]:
    add(*values)
SPECS["languages"]={"prompt":"Name a human language.","root":None,"root_label":None,"property":"P218","limit":250,
                    "scope":"Individual human languages with ISO 639-1 code claims. This starter source is not exhaustive."}
SPECS["nobel-literature"]={"prompt":"Name a winner of the Nobel Prize in Literature.","root":"Q37922","root_label":"Nobel Prize in Literature","property":"P166","limit":200,
                          "scope":"Individuals with a Nobel Prize in Literature award claim."}
# More precise than the general plays bank, use explicit author + type.
SPECS["shakespeare-plays"]={"prompt":"Name a play written by William Shakespeare.","root":"Q692","root_label":"William Shakespeare","property":"P50","limit":80,
                           "scope":"Items with William Shakespeare author and stage play instance claims."}
def query_for(key):
    s=SPECS[key];root=s["root"];p=s["property"]
    body=("?item wdt:P218 ?code." if p=="P218" else
          f"?item wdt:P50 wd:{root}; wdt:P31 wd:Q25379." if p=="P50" else
          f"?item wdt:P31 wd:Q5; wdt:{p} wd:{root}." if p in ("P106","P166") else
          f"?item (wdt:P31|wdt:P279) wd:{root}." if p=="type" else
          f"?item wdt:{p} wd:{root}.")
    return f"SELECT DISTINCT ?item ?links WHERE {{ {body} ?item wikibase:sitelinks ?links. FILTER(?links >= 2) }} ORDER BY DESC(?links) ?item LIMIT {s['limit']}"

def cache_json(cache, name, url, params):
    path=cache/(name+".json")
    if path.exists():
        v=json.loads(path.read_text(encoding="utf8"))
        if v["url"]!=url or v["params"]!=params:raise ValueError("Cache mismatch")
        return v["payload"],v["response_sha256"]
    doc,h=get_json(url,params)
    path.write_text(json.dumps({"url":url,"params":params,"response_sha256":h,"payload":doc},ensure_ascii=False),encoding="utf8")
    return doc,h

def roots(cache):
    ids=sorted({s["root"] for s in SPECS.values() if s["root"]})
    data={}
    for j in range(0,len(ids),40):
        batch=ids[j:j+40]
        doc,h=cache_json(cache,f"root-{j}",WB,{"action":"wbgetentities","ids":"|".join(batch),"props":"labels|descriptions","languages":"en","format":"json"})
        for i,e in doc["entities"].items():
            data[i]={"label": e.get("labels",{}).get("en",{}).get("value"), "description":e.get("descriptions",{}).get("en",{}).get("value"),"response_sha256":h}
    return data

def query(cache,key):
    q=query_for(key);doc,h=cache_json(cache,"query-"+key,WD,{"query":q,"format":"json"})
    ids=[]
    for row in doc["results"]["bindings"]:
        m=ENTITY_URI.fullmatch(row["item"]["value"])
        if not m:raise ValueError("Invalid entity")
        ids.append(m[1])
    if len(ids)!=len(set(ids)) or len(ids)>SPECS[key]["limit"]:raise ValueError("Unexpected result")
    return ids,{"query":q,"response_sha256":h,"returned":len(ids)}

def label_batch(cache,ids):
    name="labels-"+sha("|".join(ids).encode())[:20]
    doc,h=cache_json(cache,name,WB,{"action":"wbgetentities","ids":"|".join(ids),"props":"labels|aliases|descriptions","languages":"en","format":"json"})
    if set(doc["entities"])!=set(ids):raise ValueError("Mismatched batch")
    return {i:{"name":clean(e.get("labels",{}).get("en",{}).get("value")),
               "aliases":sorted({clean(a["value"]) for a in e.get("aliases",{}).get("en",[]) if clean(a["value"])}),
               "description":clean(e.get("descriptions",{}).get("en",{}).get("value"))}
            for i,e in doc["entities"].items()}, {"ids":ids,"response_sha256":h}

def collect(cache):
    cache.mkdir(parents=True,exist_ok=True)
    r=roots(cache)
    keys=[]
    for k,s in SPECS.items():
        if s["root"] and r[s["root"]]["label"].casefold()!=s["root_label"].casefold():
            print("ROOT MISMATCH",k,r[s["root"]],flush=True);continue
        keys.append(k)
    queries={};raw={}
    with ThreadPoolExecutor(max_workers=4) as ex:
        fs={ex.submit(query,cache,k):k for k in keys}
        for f in as_completed(fs):
            k=fs[f]
            try:
                raw[k],queries[k]=f.result()
                print(k,len(raw[k]),flush=True)
            except Exception as e:print(k,"FAILED",str(e),flush=True)
    ids=sorted({i for rows in raw.values() if len(rows)>=10 for i in rows})
    labels={};batches=[]
    with ThreadPoolExecutor(max_workers=4) as ex:
        fs={ex.submit(label_batch,cache,ids[j:j+50]):j for j in range(0,len(ids),50)}
        for f in as_completed(fs):
            part,batch=f.result();labels.update(part);batches.append(batch)
    result={"roots":r,"queries":queries,"labels":labels,"batches":sorted(batches,key=lambda b:b["ids"][0]),"ids":raw}
    (cache/"collection.json").write_text(json.dumps(result,ensure_ascii=False),encoding="utf8")
    return result
# The selected set avoids headwear/board-game duplicates and sparse stage-work
# queries. Each item is still a draft; no artificial per-class rarity estimates.
SELECTED = tuple("""languages scripts language-families sign-languages constructed-languages
festivals folk-dances costumes crafts religious-holidays art-movements painting-genres
painters paintings sculptures art-museums architecture art-techniques sculptors embroidery
castles palaces cathedrals mosques buddhist-temples archaeology ancient-cities monuments
religions greek-myth norse-myth mythical-creatures religious-texts literary-genres fairy-tales
epics poetry playwrights nobel-literature theatre-genres""".split())
EXPAND_KEYS = tuple("""scripts festivals folk-dances costumes crafts religious-holidays paintings sculptures
art-museums architecture art-techniques castles palaces cathedrals buddhist-temples ancient-cities monuments
greek-myth mythical-creatures religious-texts literary-genres fairy-tales epics poetry theatre-genres""".split())

def expansion_query(key):
    if key not in EXPAND_KEYS:raise ValueError("Unknown expansion")
    root=SPECS[key]["root"]
    if key=="scripts":body="?lang wdt:P218 ?iso; wdt:P282 ?item."
    elif key in ("fairy-tales","epics"):body=f"?item wdt:P136 wd:{root}."
    else:body=f"?kind wdt:P279 wd:{root}. ?item wdt:P31 ?kind."
    return f"SELECT DISTINCT ?item ?links WHERE {{ {body} ?item wikibase:sitelinks ?links. FILTER(?links >= 2) }} ORDER BY DESC(?links) ?item LIMIT 120"

def expand(cache):
    def get(key):
        q=expansion_query(key)
        d,h=cache_json(cache,"extra-query-"+key,WD,{"query":q,"format":"json"})
        ids=[ENTITY_URI.fullmatch(row["item"]["value"])[1] for row in d["results"]["bindings"]]
        if len(ids)!=len(set(ids)) or len(ids)>120:raise ValueError("Expansion count mismatch")
        return key,ids,{"query":q,"returned":len(ids),"response_sha256":h}
    raw={};meta={}
    with ThreadPoolExecutor(max_workers=4) as ex:
        fs={ex.submit(get,k):k for k in EXPAND_KEYS}
        for f in as_completed(fs):
            key=fs[f]
            try:k,ids,m=f.result();raw[k]=ids;meta[k]=m
            except Exception as e:print(key,"EXPANSION FAILED",str(e),flush=True)
    data=json.loads((cache/"collection.json").read_text(encoding="utf8"))
    ids=sorted({i for a in raw.values() for i in a}-set(data["labels"]))
    labels={};batches=[]
    with ThreadPoolExecutor(max_workers=4) as ex:
        for part,meta_row in ex.map(lambda batch:label_batch(cache,batch),[ids[j:j+50] for j in range(0,len(ids),50)]):
            labels.update(part);batches.append(meta_row)
    result={"ids":raw,"metadata":meta,"labels":labels,"batches":batches}
    (cache/"expansion.json").write_text(json.dumps(result,ensure_ascii=False),encoding="utf8")
    return result

def repair_entities(cache, mapping):
    ids=sorted({i for rows in mapping.values() for i in rows.values()})
    def fetch(batch):
        doc,h=cache_json(cache,"repair-details-"+sha("|".join(batch).encode())[:20],WB,{"action":"wbgetentities","ids":"|".join(batch),"props":"labels|aliases|descriptions|claims","languages":"en","format":"json"})
        result={}
        for i,e in doc["entities"].items():
            evidence={}
            for prop in ("P31","P279","P106","P571","P50","P136","P166","P361"):
                claims=e.get("claims",{}).get(prop,[])
                if claims:
                    # Retain IDs and the inception date, not unrelated personal
                    # information or media.
                    vals=[claim.get("mainsnak",{}).get("datavalue",{}).get("value") for claim in claims if claim.get("rank")!="deprecated"][:15]
                    evidence[prop]=[v.get("id",v.get("time")) for v in vals if isinstance(v,dict) and (v.get("id") or v.get("time"))]
            result[i]={"name":clean(e.get("labels",{}).get("en",{}).get("value")),"aliases":[clean(x["value"]) for x in e.get("aliases",{}).get("en",[])],"description":clean(e.get("descriptions",{}).get("en",{}).get("value")),"claims":{p:v for p,v in evidence.items() if v},"response_sha256":h}
        return result
    result={}
    with ThreadPoolExecutor(max_workers=3) as ex:
        for part in ex.map(fetch,[ids[j:j+12] for j in range(0,len(ids),12)]):result.update(part)
    return result

def export(cache,out):
    from collections import defaultdict
    from engine.catalog import normalize
    data=json.loads((cache/"collection.json").read_text(encoding="utf8"))
    controls=json.loads((ROOT/"tests/fixtures/global_culture_editorial.json").read_text(encoding="utf8"))
    mapping=json.loads((ROOT/"tests/fixtures/global_culture_repair_ids.json").read_text(encoding="utf8"))
    repairs=repair_entities(cache,mapping)
    expansion=json.loads((cache/"expansion.json").read_text(encoding="utf8")) if (cache/"expansion.json").exists() else {"ids":{},"metadata":{},"labels":{},"batches":[]}
    all_labels={**data["labels"],**expansion["labels"]}
    out.mkdir(parents=True,exist_ok=False)
    files={}
    for key in SELECTED:
        spec=SPECS[key]
        rows=[[i,data["labels"][i]["name"],data["labels"][i]["aliases"],data["labels"][i]["description"]] for i in data["ids"][key]]
        extra_rows=[[i,all_labels[i]["name"],all_labels[i]["aliases"],all_labels[i]["description"]] for i in expansion["ids"].get(key,[])]
        by_id={r[0]:r for r in [*rows,*extra_rows]}
        explicitly_reviewed={};aliases=defaultdict(list)
        mode=mapping.get(key,{})
        for raw,i in mode.items():
            record=repairs[i]
            if not record["name"] or not record["claims"]:raise ValueError("Missing repair evidence "+i)
            if i not in explicitly_reviewed:
                explicitly_reviewed[i]={"row":[i,record["name"],record["aliases"],record["description"]],
                    "claims":record["claims"],"response_sha256":record["response_sha256"],"raw_inputs":[]}
            explicitly_reviewed[i]["raw_inputs"].append(raw)
            by_id[i]=explicitly_reviewed[i]["row"]
            aliases[i].append(raw)
        for raw in controls[key][0]:
            if raw in mode:continue
            norm=normalize(raw)
            candidates=[i for i,n,a,_ in by_id.values() if norm in {normalize(x) for x in [n,*a]}]
            exact=[i for i in candidates if normalize(by_id[i][1])==norm]
            unique=exact or candidates
            if len(unique)==1:aliases[unique[0]].append(raw)
        d={"root":data["roots"].get(spec["root"]),"query":data["queries"][key],
           "query_ids_sha256":sha("|".join(r[0] for r in rows).encode()),"source_rows":rows,
           "repairs":list(explicitly_reviewed.values()),"editorial_aliases":dict(aliases),
           "expansion":{"query":expansion["metadata"][key],"ids_sha256":sha("|".join(r[0] for r in extra_rows).encode()),"rows":extra_rows} if key in expansion["metadata"] else None}
        b=(json.dumps(d,ensure_ascii=False,separators=(",",":"))+"\n").encode()
        f=key+".json";(out/f).write_bytes(b);files[f]={"rows":len(rows),"sha256":sha(b)}
    manifest={"schema":"global-culture-candidates-v1","licence":"CC0","source":WD,"activation":False,
              "exhaustive":False,"collection_date":now(),"files":files,
              "label_batches":data["batches"]+expansion["batches"]}
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf8")
    return manifest

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache",type=Path,required=True)
    p.add_argument("--out",type=Path)
    p.add_argument("--cached",action="store_true",help="Reuse completed collection rather than re-querying")
    a=p.parse_args()
    if not a.cached:collect(a.cache);expand(a.cache)
    if a.out:export(a.cache,a.out)
