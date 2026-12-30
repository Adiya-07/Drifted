"""Bounded CC0 music metadata collection. No music, lyrics or recordings."""
from pathlib import Path
import argparse,json
from concurrent.futures import ThreadPoolExecutor,as_completed
from collections import defaultdict
from tools.india_source_collect import WD,WB,get_json,sha,now,ENTITY_URI,QID
from tools.india_cinema_collect import LANGUAGES,get_labels

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/planning/music-source-packs"
# Every recipe has an explicit semantic scope, not a keyword search.
SPECS={}
def recipe(key,prompt,body,scope):
    SPECS["india-music-"+key]=(prompt,body,scope)
for lang,q in LANGUAGES.items():
    recipe("composer-"+lang,f"Name a composer credited in a {lang.title()}-language Indian film.",
           f"?w wdt:P31 wd:Q11424; wdt:P495 wd:Q668; wdt:P364 wd:{q}; wdt:P86 ?item. ?item wdt:P31 wd:Q5.",
           "Original film music or score credit; original language and country of origin.")
    recipe("song-"+lang,f"Name an Indian song originally in {lang.title()}.",
           f"?item wdt:P31 wd:Q7366; wdt:P495 wd:Q668; wdt:P407 wd:{q}. BIND(?item AS ?w)",
           "Named song of Indian origin in the requested language, not lyrics or a cover in another language.")
for label,q in {"tabla":"Q213100","sitar":"Q229205","veena":"Q959769","mridangam":"Q744831",
                "bansuri":"Q960389","sarod":"Q687406","shehnai":"Q847911","flute":"Q11405",
                "violin":"Q8355","guitar":"Q6607","piano":"Q5994"}.items():
    recipe("player-"+label,f"Name an Indian musician who plays the {label}.",
           f"?item wdt:P31 wd:Q5; wdt:P27 wd:Q668; wdt:P1303 wd:{q}. BIND(?item AS ?w)",
           "Indian musician with an explicit instrument claim; not merely someone mentioned near an instrument.")
for label,q in {"Hindustani classical":"Q1770695","Carnatic":"Q956883","qawwali":"Q512410",
                "Indian folk":"Q6022257","Indian pop":"Q3535998","Indian classical":"Q1323698",
                "rock":"Q11399","hip hop":"Q11401"}.items():
    recipe("genre-"+label.lower().replace(" ","-"),f"Name an Indian musician known for {label} music.",
           f"?item wdt:P31 wd:Q5; wdt:P27 wd:Q668; wdt:P136 wd:{q}. BIND(?item AS ?w)",
           "Indian musician with a stated repertoire or musical genre.")
for label,q in {"rapper":"Q2252262","lyricist":"Q822146","playback singer":"Q1755412",
                "composer":"Q36834","music director":"Q1198887"}.items():
    recipe("occupation-"+label.replace(" ","-"),f"Name an Indian {label}.",
           f"?item wdt:P31 wd:Q5; wdt:P27 wd:Q668; wdt:P106 wd:{q}. BIND(?item AS ?w)",
           "Indian person with the indicated occupation; not inferred from fame.")
recipe("festival","Name a music festival held in India.",
       "?item wdt:P31 wd:Q868557; wdt:P17 wd:Q668. BIND(?item AS ?w)","Music festival in India, not a single performance.")
recipe("band","Name an Indian musical band or group.",
       "?item wdt:P31 wd:Q215380; wdt:P495 wd:Q668. BIND(?item AS ?w)","Musical group originating in India.")
recipe("raga","Name a raga used in Indian classical music.",
       "?item wdt:P31 wd:Q216926. BIND(?item AS ?w)","Named raga, not a composition title or rhythm cycle.")
# Avoid an overlapping generic classical-musician prompt: two traditions
# already have distinct questions. Keep this candidate set as wide as needed.
SPECS.pop("india-music-genre-indian-classical")
SPECS.pop("india-music-occupation-music-director")

# Additional regional traditions and recording-industry categories.
for lang,q in {"Assamese":"Q29401","Odia":"Q33810","Gujarati":"Q5137","Bhojpuri":"Q33268"}.items():
    recipe("composer-"+lang.lower(),f"Name a composer credited in a {lang}-language Indian film.",
           f"?w wdt:P31 wd:Q11424; wdt:P495 wd:Q668; wdt:P364 wd:{q}; wdt:P86 ?item. ?item wdt:P31 wd:Q5.",
           "Original film music or score credit; original language and country of origin.")
recipe("record-label","Name a record label based in India.",
       "?item wdt:P31 wd:Q18127; wdt:P17 wd:Q668. BIND(?item AS ?w)","Record label based in India, not a recording.")
recipe("player-drums","Name an Indian musician who plays a drum kit.",
       "?item wdt:P31 wd:Q5; wdt:P27 wd:Q668; wdt:P1303 wd:Q128309. BIND(?item AS ?w)","Explicit drum kit instrument claim.")
for role,q in {"male":"Q580698","female":"Q1414500"}.items():
    recipe("filmfare-"+role,f"Name a singer who has won the Hindi Filmfare Award for Best {role.title()} Playback Singer.",
           f"?item wdt:P31 wd:Q5; wdt:P166 wd:{q}. BIND(?item AS ?w)",
           "Winner of the specified Hindi Filmfare playback award, not a nominee or winner of another category.")

recipe("singer","Name an Indian singer.",
       "?item wdt:P31 wd:Q5; wdt:P27 wd:Q668; wdt:P106 wd:Q177220. BIND(?item AS ?w)","Indian vocalist, including independent and film music.")
recipe("album","Name a music album originating in India.",
       "?item wdt:P31 wd:Q482994; wdt:P495 wd:Q668. BIND(?item AS ?w)","Album of Indian origin; not an individual song.")
recipe("instrument","Name a musical instrument originating in India.",
       "?item wdt:P31/wdt:P279* wd:Q34379; wdt:P495 wd:Q668. BIND(?item AS ?w)","Instrument of Indian origin, not just an imported instrument played in India.")

def query_for(qid,limit):
    if qid not in SPECS or not isinstance(limit,int) or not 1<=limit<=100:raise ValueError("Invalid recipe or limit")
    return f"SELECT ?item (SAMPLE(?w) AS ?witness) ?links WHERE {{ {SPECS[qid][1]} ?item wikibase:sitelinks ?links. }} GROUP BY ?item ?links ORDER BY DESC(?links) ?item LIMIT {limit}"

def collect_one(qid,limit):
    query=query_for(qid,limit);doc,digest=get_json(WD,{"query":query,"format":"json"})
    rows=[];seen=set()
    for b in doc["results"]["bindings"]:
        i=ENTITY_URI.fullmatch(b["item"]["value"]);w=ENTITY_URI.fullmatch(b["witness"]["value"])
        if not i or not w or i[1] in seen:raise ValueError("Invalid entity evidence")
        seen.add(i[1]);rows.append((i[1],w[1]))
    if len(rows)>limit:raise ValueError("Source exceeded limit")
    return rows,{"query":query,"response_sha256":digest,"returned":len(rows)}

def collect(out,limit):
    out.mkdir(parents=True,exist_ok=False)
    raw={};metadata={};failures={}
    with ThreadPoolExecutor(max_workers=4) as ex:
        jobs={ex.submit(collect_one,q,limit):q for q in SPECS}
        for job in as_completed(jobs):
            q=jobs[job]
            try:
                raw[q],metadata[q]=job.result();print(q,len(raw[q]),flush=True)
            except Exception as e:failures[q]=str(e);print(q,"FAILED",e,flush=True)
    # Skip sparse banks before fetching labels. They do not count as playable.
    selected={q:r for q,r in raw.items() if len(r)>=20}
    ids=sorted({i for v in selected.values() for i,_ in v})
    labels={};batch_evidence=[]
    batches=[ids[i:i+50] for i in range(0,len(ids),50)]
    with ThreadPoolExecutor(max_workers=4) as ex:
        for batch,(part,digest) in zip(batches,ex.map(get_labels,batches)):
            labels.update(part);batch_evidence.append({"ids":batch,"sha256":digest})
    # Small, reviewable shards; omit repeated aliases from other languages.
    rows=[]
    for q,v in sorted(selected.items()):
        for i,w in v:
            if labels[i]["labels"].get("en"):
                rows.append({"question_id":q,"qid":i,"witness":w,"labels":labels[i]["labels"]})
    files={}
    for n in range(0,len(rows),125):
        name=f"music-{n//125+1:02}.jsonl"
        data="".join(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n" for r in rows[n:n+125]).encode()
        (out/name).write_bytes(data);files[name]={"rows":len(rows[n:n+125]),"sha256":sha(data)}
    (out/"summary.json").write_text(json.dumps({"schema":"india-music-source-v1","source":WD,"licence":"CC0","exhaustive":False,"collected_at":now(),"limit":limit,"queries":metadata,"files":files,"failed":failures,"label_batches":batch_evidence},indent=2)+"\n",encoding="utf8")
    print("exported",len(rows),"banks",len(selected),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--limit",type=int,default=60)
    a=p.parse_args();collect(a.out,a.limit)
