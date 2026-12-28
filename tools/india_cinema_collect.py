"""Collect bounded Indian film/TV candidates with explicit Wikidata claims.

Every exported record has a film/series witness. Labels and aliases are
source candidates, not a production answer bank or measured rarity.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import re

from tools.india_source_collect import WD, WB, LANGS, QID, ENTITY_URI, get_json, clean, sha, now

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/planning/cinema-source-packs"
LANGUAGES = {"hindi":"Q1568","tamil":"Q5885","telugu":"Q8097","malayalam":"Q36236",
             "kannada":"Q33673","bengali":"Q9610","marathi":"Q1571","punjabi":"Q58635"}
GENRES = {"comedy":"Q157443","horror":"Q200092","drama":"Q130232","romance":"Q1054574",
          "action":"Q188473","thriller":"Q2484376","crime":"Q959790","science-fiction":"Q471839",
          "sports":"Q1339864","documentary":"Q93204","animated":"Q202866"}
ROLES = {"actor":"P161","director":"P57","producer":"P162","screenwriter":"P58","cinematographer":"P344"}
SPECS = {
    **{f"india-films-{k}": (f"Name an Indian film originally made in {k.title()}.","language",v) for k,v in LANGUAGES.items()},
    **{f"india-films-{k}": (f"Name an Indian {k.replace('-', ' ')} film.","genre",v) for k,v in GENRES.items()},
    **{f"india-film-{k}": (f"Name a person credited as a {k} in an Indian film.","credit",v) for k,v in ROLES.items()},
    "india-tv-series": ("Name a television series produced in India.","tv","Q5398426"),
}
# Fix an article without changing the research predicate.
SPECS["india-film-actor"] = ("Name an actor credited in an Indian film.","credit","P161")
STATEMENT = re.compile(r"https?://www\.wikidata\.org/entity/statement/(Q[1-9][0-9]*)-([0-9a-f-]+)\Z",re.I)

def query_for(qid, limit, witnesses=()):
    if qid not in SPECS or type(limit) is not int or not 1 <= limit <= 150:
        raise ValueError("Invalid cinema recipe or limit")
    _, mode, target = SPECS[qid]
    kind = "Q5398426" if mode == "tv" else "Q11424"
    if witnesses and (mode != "credit" or not all(QID.fullmatch(q) for q in witnesses)):
        raise ValueError("Invalid witness constraint")
    restriction = "VALUES ?film { " + " ".join("wd:"+q for q in witnesses) + " }" if witnesses else ""
    body = f"""{restriction}
      ?film wdt:P495 wd:Q668; p:P31 ?typeS; p:P495 ?countryS.
      ?countryS a wikibase:BestRank; ps:P495 wd:Q668.
      ?typeS a wikibase:BestRank; ps:P31 ?kind."""
    if mode == "genre":
        body += f"""VALUES ?kind {{ wd:{kind} wd:{target} }}
          {{ ?film wdt:P136 wd:{target}; p:P136 ?scopeS.
             ?scopeS a wikibase:BestRank; ps:P136 wd:{target}. }}
          UNION {{ ?typeS ps:P31 wd:{target}. BIND(?typeS AS ?scopeS) }}
          BIND(?film AS ?item)"""
    else:
        body += f"VALUES ?kind {{ wd:{kind} }} ?film wdt:P31 wd:{kind}."
        if mode == "language":
            body += f"""?film wdt:P364 wd:{target}; p:P364 ?scopeS.
                ?scopeS a wikibase:BestRank; ps:P364 wd:{target}. BIND(?film AS ?item)"""
        elif mode == "credit":
            body += f"""?film wdt:{target} ?item; p:{target} ?scopeS.
                ?scopeS a wikibase:BestRank; ps:{target} ?item.
                ?item wdt:P31 wd:Q5."""
        else:
            body += " BIND(?typeS AS ?scopeS) BIND(?film AS ?item)"
    body += " ?item wikibase:sitelinks ?links."
    return ("SELECT ?item (SAMPLE(CONCAT(STR(?film),\"|\",STR(?typeS),\"|\","
            "STR(?countryS),\"|\",STR(?scopeS))) AS ?evidence) ?links WHERE { "
            + body + f" }} GROUP BY ?item ?links ORDER BY DESC(?links) ?item LIMIT {limit}")

def parse_rows(payload, qid, limit):
    result = []
    seen = set()
    for row in payload["results"]["bindings"]:
        item = ENTITY_URI.fullmatch(row["item"]["value"])
        bits = row["evidence"]["value"].split("|")
        if not item or len(bits) != 4:
            raise ValueError("Malformed entity or evidence")
        witness = ENTITY_URI.fullmatch(bits[0])
        if not witness:
            raise ValueError("Malformed film witness")
        ids = [STATEMENT.fullmatch(v) for v in bits[1:]]
        if not all(v and v[1].upper() == witness[1] for v in ids):
            raise ValueError("Evidence belongs to a different entity")
        if item[1] in seen or (SPECS[qid][1] != "credit" and item[1] != witness[1]):
            raise ValueError("Unexpected duplicate or film identity")
        seen.add(item[1])
        links = int(row["links"]["value"])
        if links < 0:
            raise ValueError("Invalid sitelink count")
        result.append(dict(qid=item[1], witness=witness[1], statements=bits[1:], sitelinks=links))
    if len(result) > limit:
        raise ValueError("Query exceeded limit")
    return result

def collect_rows(qid, limit, witnesses=()):
    query = query_for(qid, limit, witnesses)
    payload, digest = get_json(WD, {"query":query,"format":"json"})
    return parse_rows(payload, qid, limit), dict(query=query, query_response_sha256=digest)

def get_labels(batch):
    payload, digest = get_json(WB, {"action":"wbgetentities","ids":"|".join(batch),
        "props":"labels|aliases","languages":"|".join(LANGS),"format":"json"})
    entries = payload["entities"]
    if set(entries) != set(batch):
        raise ValueError("Unexpected entity batch")
    labels = {}
    for qid, e in entries.items():
        if e.get("id") != qid:
            raise ValueError("Wrong entity returned")
        labels[qid] = {"labels":{k:clean(v["value"]) for k,v in e.get("labels",{}).items() if k in LANGS},
                       "aliases":{k:sorted({clean(a["value"]) for a in v if clean(a["value"])})
                                  for k,v in e.get("aliases",{}).items() if k in LANGS}}
    return labels, digest

def collect(out, limit=60):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    results, metadata, failed = {}, {}, {}
    def run(ids, witnesses=()):
        with ThreadPoolExecutor(max_workers=3) as executor:
            jobs = {executor.submit(collect_rows,q,limit,witnesses):q for q in ids}
            for job in as_completed(jobs):
                q = jobs[job]
                try:
                    results[q],metadata[q] = job.result()
                    print(q,len(results[q]),flush=True)
                except Exception as e:
                    failed[q] = str(e)
                    print(q,"FAILED",str(e),flush=True)
    run([q for q in SPECS if SPECS[q][1] != "credit"])
    # Bound expensive join by known Indian film witnesses, not by selecting
    # people based on profession/citizenship. Coverage is not exhaustive.
    witnesses = list(dict.fromkeys(r["witness"] for q in SPECS if SPECS[q][1] == "language"
                                  for r in results.get(q,[])[:30]))
    if witnesses:
        run([q for q in SPECS if SPECS[q][1] == "credit"],witnesses)
    else:
        failed.update({q:"No film witnesses" for q in SPECS if SPECS[q][1] == "credit"})
    ids = sorted({r["qid"] for v in results.values() for r in v})
    label_batches = [ids[i:i+50] for i in range(0,len(ids),50)]
    labels, label_evidence = {}, []
    with ThreadPoolExecutor(max_workers=3) as executor:
        for batch,(part,digest) in zip(label_batches,executor.map(get_labels,label_batches)):
            labels.update(part)
            label_evidence.append({"ids":batch,"response_sha256":digest})
    for qid, rows in sorted(results.items()):
        exported = [dict(r,**labels[r["qid"]],source_license="CC0",review_status="source_candidate")
                    for r in rows if labels[r["qid"]]["labels"].get("en")]
        raw = "".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in exported).encode()
        (out/(qid+".jsonl")).write_bytes(raw)
        metadata[qid].update(file=qid+".jsonl",sha256=sha(raw),rows=len(exported),returned=len(rows))
    manifest = {"schema":"india-cinema-source-v1","collected_at":now(),"source":WD,"label_endpoint":WB,
                "licence":"CC0","licence_url":"https://www.wikidata.org/wiki/Wikidata:Licensing",
                "limit":limit,"exhaustive":False,"witnesses":witnesses,"label_batches":label_evidence,
                "questions":metadata,"failures":failed}
    (out/"summary.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    return manifest

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--limit",type=int,default=60)
    a=p.parse_args()
    m=collect(a.out,a.limit)
    print(json.dumps({q:r["rows"] for q,r in m["questions"].items()},indent=2))
