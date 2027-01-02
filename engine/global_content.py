"""Load verified-format Phase 12 content only into the isolated Explore catalog."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import gzip
import hashlib
import json

from . import familiarity, explore_priors
from .catalog import normalize, require_id
from .practice import theme_for

ROOT = Path(__file__).resolve().parents[1]/"data/global-content"
TARGET = 50

@lru_cache(maxsize=1)
def load():
    manifest=json.loads((ROOT/"manifest.json").read_text(encoding="utf8"))
    if manifest["schema"]!="global-content-v1":
        raise ValueError("Unknown Global content manifest")
    questions=[]
    seen=set()
    for theme, pack in sorted(manifest["packs"].items()):
        raw=b"".join((ROOT/part).read_bytes() for part in pack["parts"])
        if hashlib.sha256(raw).hexdigest()!=pack["sha256"]:
            raise ValueError("Global content pack digest mismatch")
        rows=json.loads(gzip.decompress(raw))
        if len(rows)!=pack["questions"] or sum(len(q["rows"]) for q in rows)!=pack["answers"]:
            raise ValueError("Global content manifest counts differ")
        for q in rows:
            require_id(q["id"],"Global question ID")
            if q["id"] in seen or q["category"]!=theme or q["source"] not in manifest["sources"]:
                raise ValueError("Invalid or duplicate Global question")
            if q["scope"] not in {"global","shared"} or len(q["rows"])<12:
                raise ValueError("Invalid Global question scope")
            seen.add(q["id"])
            questions.append(q)
    return manifest["sources"],questions

def extend(catalog, mapping):
    """Attach additions; do not change existing IDs, versions or answer banks."""
    sources,questions=load()
    review=json.loads((ROOT/"quality-review.json").read_text(encoding="utf8"))
    if review["schema"]!="global-quality-v1" or set(review["sources"]) & set(sources):
        raise ValueError("Invalid Global quality review")
    sources={**sources,**review["sources"]}
    if set(review["questions"]) - {q["id"] for q in questions}:
        raise ValueError("Unknown Global review question")
    mapping=dict(mapping)
    existing={q["id"] for q in catalog["questions"]}
    counts=Counter(theme_for(q) for q in catalog["questions"]
                   if mapping[q["id"]] in {"global","shared"} and not q.get("parent_questions")
                   and not (q["id"]=="p4-music-genres" and "bulk-music-genres" in existing))
    # Source-backed candidate packs may include more than target; preserve
    # existing themes and use deterministic order. Counts exclude derivatives.
    catalog["sources"]={**catalog["sources"],**sources}
    for q in questions:
        qid=q["id"]
        if qid in existing:raise ValueError("Duplicate Global content attachment")
        if counts[q["category"]]>=TARGET:continue
        records=[]
        values=[]
        labels=set()
        patch=review["questions"].get(qid,{})
        rows=[(ident,name,list(aliases),signal,q["source"]) for ident,name,aliases,signal in q["rows"]]
        remove=set(patch.get("remove_names",[]))
        rename=patch.get("rename",{})
        if remove - {r[1] for r in rows} or set(rename) - {r[0] for r in rows}:
            raise ValueError("Global quality review no longer matches source bank")
        additions=patch.get("add_aliases",{})
        drops=patch.get("drop_aliases",{})
        evidence=patch.get("evidence_sources",{})
        if any(not ids or set(ids)-set(sources) for ids in evidence.values()):
            raise ValueError("Unknown Global identity review source")
        if (set(additions) | set(drops) | set(evidence)) - {r[0] for r in rows}:
            raise ValueError("Unknown Global alias repair target")
        updated=[]
        for ident,name,aliases,signal,source in rows:
            if name in remove:
                continue
            if ident in rename:
                old=name
                name=rename[ident]
                aliases=[a for a in aliases if normalize(a)!=normalize(name)]
                if normalize(old)!=normalize(name):
                    aliases.append(old)
            discarded={normalize(a) for a in drops.get(ident,[])}
            if discarded - {normalize(a) for a in aliases}:
                raise ValueError("Global alias removal no longer matches source bank")
            aliases=[a for a in aliases if normalize(a) not in discarded]
            aliases.extend(additions.get(ident,[]))
            updated.append((ident,name,aliases,signal,source))
        for row in patch.get("add",[]):
            if row["source"] not in sources:
                raise ValueError("Unknown review source")
            updated.append((row["identity"],row["name"],row["aliases"],None,row["source"]))
        for source_id,name,aliases,signal,source in updated:
            key=normalize(name)
            if not key or key in labels:raise ValueError("Duplicate Global canonical")
            labels.add(key)
            aid=qid+"-"+hashlib.sha256(source_id.encode()).hexdigest()[:24]
            records.append({"id":aid,"name":name,"source_ids":list(dict.fromkeys([source,*evidence.get(source_id,[])])),
                            "aliases":[{"text":a,"basis":"reviewed"} for a in aliases]})
            values.append(tuple(signal) if isinstance(signal,list) else signal)
        aliases_seen=dict()
        for answer in records:
            for alias in answer["aliases"]:
                k=normalize(alias["text"])
                if not k or k in labels or (k in aliases_seen and aliases_seen[k]!=answer["id"]):
                    raise ValueError(f"Conflicting Global alias in {qid}: {alias['text']}")
                aliases_seen[k]=answer["id"]
        if len({a["id"] for a in records})!=len(records):raise ValueError("Duplicate Global answer ID")
        # Unknown familiarity is deliberately not given a fabricated ranking.
        tiers=dict(zip((a["id"] for a in records),familiarity.rank(values))) if any(v is not None for v in values) else {}
        if qid == "global12-cinema-cinema-animation":
            tiers = explore_priors.reviewed(records, explore_priors.ANIMATION, tiers)
        if qid in explore_priors.LABELS:
            tiers = explore_priors.reviewed(records, explore_priors.LABELS[qid])
        question={"id":qid,"version":patch.get("version",2) if patch else 1,"prompt":q["prompt"],"category":q["category"],
                  "scope":"global","as_of":catalog["snapshot_date"],
                  "accepted_scope":"English source-backed beta bank; not exhaustive. Report missing valid answers. "+(
                      "Use a single word made of English letters." if q.get("single_word") else ""),
                  "expected_answers":len(records),"review_only":True,"source_ids":sorted({sid for a in records for sid in a["source_ids"]}),
                  "answers":records,"explore_tiers":tiers,"single_word":bool(q.get("single_word"))}
        catalog["questions"].append(question)
        mapping[qid]=q["scope"]
        counts[q["category"]]+=1
    return mapping
