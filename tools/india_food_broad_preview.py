"""Question-scoped Food membership drafts with explicit evidence and no live import."""
from __future__ import annotations
import csv
import hashlib
import json
from pathlib import Path
from collections import defaultdict
from urllib.parse import urlparse

from engine.catalog import normalize
from engine.match import AnswerMatcher

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs" / "planning"
LEDGER = PLAN / "food-broad-preview.csv"
SCOPES = {
    "india-lentil-dishes": ("Name an Indian dish made with pulses or pulse flour.",
        "A named Indian preparation using lentils, beans, chickpeas or pulse flour as a customary ingredient; raw pulses excluded."),
    "india-potato-dishes": ("Name an Indian dish made with potatoes.",
        "Named Indian preparations customarily containing potato, not merely optional garnish; sweet potato alone excluded."),
    "india-milk-sweets": ("Name an Indian sweet made with milk or milk solids.",
        "Named sweet or dessert with milk, khoa, chhena, yogurt or similar dairy as a substantial characteristic ingredient; drinks excluded."),
    "india-chicken-dishes": ("Name an Indian chicken dish.",
        "Named chicken preparation, including a named chicken-specific variation of a general dish; generic meat dishes excluded."),
    "india-fish-dishes": ("Name an Indian fish dish.",
        "Named Indian preparation featuring fish, including a fish chutney; prawn or shellfish alone excluded."),
    "india-coconut-dishes": ("Name an Indian dish made with coconut.",
        "Named Indian preparation with coconut or coconut milk as a customary ingredient; isolated optional topping excluded."),
    "india-rice-flour-dishes": ("Name an Indian dish made using rice flour.",
        "Named preparation using rice flour or ground rice batter as a normal ingredient; plain cooked whole rice alone excluded."),
    "india-jaggery-sweets": ("Name an Indian sweet commonly made with jaggery.",
        "Named sweet preparation with a documented traditional jaggery version; raw jaggery itself or sugar-only dishes excluded."),
    "india-traditional-drinks": ("Name a traditional non-alcoholic Indian drink.",
        "Named traditional beverages associated with India; brands, plain water, alcoholic drinks and raw ingredients excluded."),
}
HOSTS = {"www.incredibleindia.gov.in","www.prod.incredibleindia.gov.in",
         "www.pmindia.gov.in","dmsoutheast.delhi.gov.in","www.wikidata.org","agritech.tnau.ac.in","www.pib.gov.in","fibkerala.gov.in","pbdindia.gov.in"}

def load_facts():
    values = {}
    for line in (PLAN / "food-relations" / "candidates.jsonl").read_text(encoding="utf-8").splitlines():
        row=json.loads(line)
        values[row["statement_id"]]=row
    return values

def build_preview(path=LEDGER):
    facts=load_facts()
    names=defaultdict(list)
    for p in (PLAN/"source-packs").glob("food-*/candidates.jsonl"):
        for line in p.read_text(encoding="utf-8").splitlines():
            row=json.loads(line); names[row["entity_id"]].append(row["canonical"])
    banks=defaultdict(list)
    keys=defaultdict(set)
    with path.open(encoding="utf-8",newline="") as fh:
        for row in csv.DictReader(fh):
            qid, name = row["question_id"], row["canonical"]
            url=urlparse(row["source_url"])
            if (qid not in SCOPES or not normalize(name) or url.scheme!="https" or url.hostname not in HOSTS
                    or not row["locator"] or row["review_status"]!="source_checked_candidate"):
                raise ValueError("Invalid broad Food membership")
            identity=row["entity_id"]
            if identity:
                statement=row["locator"].split(" (",1)[0]
                fact=facts.get(statement)
                if (not fact or fact["entity_id"]!=identity or fact["source_url"]!=row["source_url"]
                        or fact["source_license"]!="CC0" or normalize(name) not in {normalize(n) for n in names[identity]}):
                    raise ValueError("Broad Food statement does not support recorded entity")
            elif url.hostname=="www.wikidata.org":
                raise ValueError("Missing structured claim identity")
            aliases=[v.strip() for v in row["alias_candidates"].split("|") if v.strip()]
            for key in set(map(normalize,[name,*aliases])):
                if not key or key in keys[qid]:
                    raise ValueError(f"Colliding label: {qid}/{key}")
                keys[qid].add(key)
            aid="preview-"+hashlib.sha256((qid+"\0"+(identity or normalize(name))).encode()).hexdigest()[:16]
            if any(v["id"]==aid for v in banks[qid]):
                raise ValueError("Duplicated claim identity")
            banks[qid].append({"id":aid,"name":name,"source_ids":[row["source_url"]],
                               "aliases":[{"text":v,"basis":"reviewed"} for v in aliases]})
    if set(banks)!=set(SCOPES):
        raise ValueError("Missing broad Food bank")
    return {"questions":[{"id":qid,"prompt":SCOPES[qid][0],"accepted_scope":SCOPES[qid][1],
                           "suffixes":[],"answers":banks[qid]} for qid in sorted(banks)]}

def check_preview(catalog):
    matcher=AnswerMatcher(catalog)
    wrong={
        "india-lentil-dishes": ["Raw lentils","Plain steamed rice","Butter chicken"],
        "india-potato-dishes":["Raw potato","Sweet potato fry","Plain boiled rice"],
        "india-milk-sweets":["Lassi","Malai chicken","Plain milk"],
        "india-chicken-dishes":["Mutton rogan josh","Fish curry","Raw chicken"],
        "india-fish-dishes":["Prawn curry","Raw pomfret","Butter chicken"],
        "india-coconut-dishes":["Coconut oil","Raw coconut","Plain milk"],
        "india-rice-flour-dishes":["Plain cooked rice","Wheat flour","Rice"],
        "india-jaggery-sweets":["Jaggery","Sugar","Salted lassi"],
        "india-traditional-drinks":["Water","Kingfisher beer","Pani puri"],
    }
    reports=[]
    for question in catalog["questions"]:
        qid=question["id"]
        pairs=[(a["id"],v) for a in question["answers"]
               for v in [a["name"],*[x["text"] for x in a["aliases"]]]]
        direct=sum(matcher.validate(qid,v).get("answer",{}).get("id")==aid for aid,v in pairs)
        false_accepts=[v for v in wrong[qid] if matcher.validate(qid,v)["status"]=="accepted"]
        reports.append({"question_id":qid,"candidate_entities":len(question["answers"]),
                        "known_input_regressions":len(pairs),"direct_identity_matches":direct,
                        "scope_negative_controls":len(wrong[qid]),"false_accepts":false_accepts})
    return {"active_import":False,"questions":reports}

if __name__=="__main__":
    print(json.dumps(check_preview(build_preview()),indent=2))
