"""Collect evidence-bearing Wikidata food relations for proposed question membership.

Uses only verified candidate IDs from saved CC0 packs. Missing statements are
not negative evidence; claims need independent scope review. No live import.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import json

from tools.india_source_collect import WB, QID, LANGS, get_json, clean, sha, write_pack
from tools.india_source_review import load_pack

PROPERTIES = {"P31": "classification", "P2012": "cuisine", "P495": "origin",
              "P527": "part_or_component", "P4543": "listed_ingredient",
              "P186": "material"}


def food_ids(packs, limit):
    if type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError("Food relation cap must be 1–1,000")
    ids = sorted({r["entity_id"][3:] for _, rows in packs for r in rows if r["theme"] == "food"},
                 key=lambda x: int(x[1:]))
    return ids[:limit], len(ids)


def relations(payload, ids):
    entries = payload.get("entities", {})
    if set(entries) != set(ids):
        raise ValueError("Claim response does not match requested IDs")
    rows = []
    for qid in ids:
        e = entries[qid]
        if "missing" in e:
            continue
        if e.get("id") != qid:
            raise ValueError("Claim entity identity mismatch")
        for prop, kind in PROPERTIES.items():
            for claim in e.get("claims", {}).get(prop, []):
                if claim.get("rank") == "deprecated":
                    continue
                snak = claim.get("mainsnak", {})
                value = snak.get("datavalue", {}).get("value", {})
                if snak.get("snaktype") != "value" or not isinstance(value, dict):
                    continue
                target = value.get("id")
                if not isinstance(target, str) or not QID.fullmatch(target):
                    continue
                sid = claim.get("id", "")
                if not isinstance(sid, str) or not sid.startswith(qid + "$"):
                    raise ValueError("Claim locator is invalid")
                rows.append({"entity_id": "wd:" + qid, "relation": kind, "property_id": prop,
                             "target_id": "wd:" + target, "statement_id": sid,
                             "source_url": f"https://www.wikidata.org/wiki/{qid}",
                             "source_license": "CC0", "review_status": "candidate_unreviewed"})
    return rows


def collect(packs, limit, fetch=get_json):
    ids, total = food_ids(packs, limit)
    rows, hashes = [], []
    for at in range(0, len(ids), 50):
        batch = ids[at:at+50]
        obj, digest = fetch(WB, {"action":"wbgetentities", "ids":"|".join(batch),
                                 "props":"claims","format":"json"})
        rows.extend(relations(obj,batch))
        hashes.append(digest)
    # Get the labels of targets (cuisines, ingredients, etc.) to make evidence
    # readable without pretending the label itself proves membership.
    targets = sorted({r["target_id"][3:] for r in rows}, key=lambda x: int(x[1:]))
    target_labels, label_hashes = {}, []
    for at in range(0, len(targets), 50):
        batch = targets[at:at+50]
        obj, digest = fetch(WB, {"action":"wbgetentities","ids":"|".join(batch),
                                 "props":"labels","languages":"en","format":"json"})
        label_hashes.append(digest)
        entries = obj.get("entities", {})
        if set(entries) != set(batch):
            raise ValueError("Target label response does not match requested IDs")
        target_labels.update({qid: clean(v.get("labels",{}).get("en",{}).get("value")) for qid,v in entries.items()})
    groups = defaultdict(set)
    for row in rows:
        row["target_label"] = target_labels[row["target_id"][3:]]
        groups[(row["property_id"],row["target_id"],row["target_label"])].add(row["entity_id"])
    clusters = [{"property":prop, "target_id":target,"target_label":label,"candidate_count":len(members)}
                for (prop,target,label),members in sorted(groups.items(), key=lambda p:(-len(p[1]), p[0]))]
    return rows, {"source":WB,"license":"CC0","food_candidate_ids_total":total,
                  "requested_entity_cap":limit,"entities_queried":len(ids),
                  "entities_with_at_least_one_relation":len({r["entity_id"] for r in rows}),
                  "claim_response_sha256":hashes,"label_response_sha256":label_hashes,
                  "statement_count":len(rows),"relation_counts":dict(Counter(r["relation"] for r in rows)),
                  "top_relation_clusters":clusters[:100], "note":"Statement hints only. Cuisine is not exclusive nationality; parts/materials can be minor ingredients. Missing claims are not rejection evidence."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packs",type=Path,nargs="+")
    p.add_argument("--limit",type=int,default=500)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    out=a.out.resolve()
    data=(Path(__file__).resolve().parents[1]/"data").resolve()
    if out == data or data in out.parents or out.exists():
        p.error("Choose a fresh output directory outside live data")
    print(json.dumps(write_pack(out,*collect([load_pack(x) for x in a.packs], a.limit)),ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
