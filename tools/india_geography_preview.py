"""Candidate-only India Geography review. Never updates the active catalog."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse

from engine.catalog import build_catalog, normalize
from engine.match import AnswerMatcher
from tools.india_food_playtest import play

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
LEDGER = ROOT / "docs/planning/geography-preview.csv"
INVENTORY = ROOT / "docs/planning/india-global-inventory.csv"
SCOPES = {
    "india-seaports": ("Name a seaport in India.", "Named coastal or tidal-river seaports in India; no inland dry ports or cities without a qualifying port."),
    "india-dams": ("Name a dam in India.", "Named dam structures in India. Rivers, reservoirs and power stations alone do not qualify."),
    "india-islands": ("Name an island in India.", "Individual named islands, including river islands; not whole archipelagos or mainland beaches."),
    "india-mountain-ranges": ("Name a mountain range or hill range in India.", "Named ranges and hill groups partly or wholly in India; not individual peaks or hill stations."),
    "india-lakes": ("Name a lake in India.", "Named lakes and reservoirs in India, including lagoons commonly called lakes; not rivers or seas."),
    "india-waterfalls": ("Name a waterfall in India.", "Named waterfalls in India; not dams, rivers or towns by themselves."),
    "india-beaches": ("Name a beach in India.", "Named coastal beaches in India; coastal towns alone do not qualify."),
    "india-airports": ("Name an airport in India.", "Named civilian or civil-enclave airports in India, including those documented in dated operating lists. Recognized names and unambiguous airport codes qualify."),
}
INHERIT = {
    "india-lakes": "p42-south-lakes",
    "india-waterfalls": "p42-south-waterfalls",
    "india-beaches": "p41-south-coast",
    "india-airports": "p42-south-airports",
}
# The regional bank remains untouched. Kovalam (TN) and Kovalam (Kerala)
# are distinct beaches: do not guess based on a bare name.
EXCLUDED_INHERITED = {"india-beaches": {"kovalambeach"}}
HOSTS = {
    "www.pib.gov.in", "dharma.cwc.gov.in", "lakshadweep.gov.in",
    "andamannicobar.gov.in", "industries.andamannicobar.gov.in",
    "www.incredibleindia.gov.in", "www.prod.incredibleindia.gov.in",
    "www.textbookcorp.tn.gov.in", "samagra.kite.kerala.gov.in",
    "www.moef.gov.in", "himachaltourism.gov.in", "maharashtratourism.gov.in",
    "cdnbbsr.s3waas.gov.in", "www.assam.gov.in", "www.keralatourism.org",
    "tourism.andamannicobar.gov.in", "www.goa.gov.in", "www.tourism.rajasthan.gov.in",
}
NEGATIVES = {
    "india-seaports": ["Delhi", "Hyderabad Airport", "Port of Singapore", "Colombo Port", "Lake", "Railway Station", "Mumbai Airport", "Indian Ocean"],
    "india-dams": ["Kaveri River", "Nile", "Lakshadweep", "Hoover Dam", "Three Gorges Dam", "Stanley Reservoir", "water", "Dam"],
    "india-islands": ["Mumbai Airport", "Sri Lanka", "Bali", "Madagascar", "Lakshadweep", "India", "Andaman and Nicobar Islands", "Indian Ocean"],
    "india-mountain-ranges": ["Mount Everest", "Ooty", "Rocky Mountains", "Alps", "Sahara", "Kochi", "Mount Fuji", "K2"],
    "india-lakes": ["Ganga", "Indian Ocean", "Bay of Bengal", "Lake Victoria", "Lake Superior", "Nile", "Mettur Dam", "water"],
    "india-waterfalls": ["Niagara Falls", "Victoria Falls", "Angel Falls", "Lake Pichola", "Ganga River", "Mettur Dam", "Chennai", "water"],
    "india-beaches": ["Delhi", "Ooty", "Bondi Beach", "Miami Beach", "Copacabana Beach", "Bay of Bengal", "Dal Lake", "coast"],
    "india-airports": ["London Heathrow", "Dubai Airport", "Singapore Changi", "Colombo Airport", "Chennai Port", "Railway Station", "LHR", "airport"],
}


def build_drafts(base=None, ledger=LEDGER):
    base = build_catalog(DATA) if base is None else base
    by_id = {q["id"]: q for q in base["questions"]}
    banks = {qid: {} for qid in SCOPES}

    def add(qid, name, aliases, urls, evidence):
        key = normalize(name)
        if not key or not urls or any(urlparse(u).scheme != "https" for u in urls):
            raise ValueError("Missing name or HTTPS evidence: " + name)
        if key in banks[qid]:
            raise ValueError("Duplicate canonical candidate: " + name)
        aid = "india-geo-preview-" + hashlib.sha256((qid + "\0" + key).encode()).hexdigest()[:20]
        unique = {}
        for alias in aliases:
            n = normalize(alias)
            if not n:
                raise ValueError("Empty alias")
            if n != key:
                unique.setdefault(n, alias)
        banks[qid][key] = {
            "id": aid, "name": name, "source_ids": sorted(set(urls)),
            # Accepted inside isolated review only; not approval for live play.
            "aliases": [{"text": a, "basis": "reviewed"} for a in unique.values()],
            "candidate_evidence": evidence,
        }

    with Path(ledger).open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames != ["question_id", "canonical", "alias_candidates", "source_url", "locator", "review_status", "licence_status"]:
            raise ValueError("Invalid geography ledger schema")
        for row in reader:
            qid, url = row["question_id"], row["source_url"]
            if (qid not in SCOPES or not row["locator"] or urlparse(url).hostname not in HOSTS
                    or row["review_status"] != "source_checked_candidate"
                    or row["licence_status"] != "review_required"):
                raise ValueError("Invalid candidate evidence")
            add(qid, row["canonical"], [a.strip() for a in row["alias_candidates"].split("|") if a.strip()],
                [url], {"kind": "source_checked_candidate", "locator": row["locator"], "licence_status": row["licence_status"]})

    for qid, origin in INHERIT.items():
        for a in by_id[origin]["answers"]:
            key = normalize(a["name"])
            if qid == "india-beaches" and (not key.endswith("beach") or key in EXCLUDED_INHERITED[qid]):
                continue
            # Keep the independently sourced row when the exact canonical overlaps.
            # Never merge differently named features merely because their names are similar.
            if key in banks[qid]:
                continue
            urls = [base["sources"][sid]["url"] for sid in a["source_ids"]]
            # Legacy grouped sources are not fresh item-level evidence; no new aliases inferred.
            aliases = [v["text"] for v in a["aliases"] if v["basis"] == "reviewed"]
            add(qid, a["name"], aliases, urls,
                {"kind": "inherited_legacy_candidate", "question_id": origin, "answer_id": a["id"], "licence_status": "review_required"})

    questions = []
    for qid, (prompt, scope) in SCOPES.items():
        answers = list(banks[qid].values())
        keys = {}
        for a in answers:
            for label in [a["name"], *(v["text"] for v in a["aliases"])]:
                key = normalize(label)
                if key in keys and keys[key] != a["id"]:
                    raise ValueError(f"Conflicting geography label in {qid}: {label}")
                keys[key] = a["id"]
        if not answers:
            raise ValueError("Empty candidate question")
        questions.append({"id": qid, "prompt": prompt, "accepted_scope": scope,
                          "suffixes": [], "answers": answers, "preview_status": "new_candidate"})
    return {"questions": questions}


def build_preview():
    base = build_catalog(DATA)
    by_id = {q["id"]: q for q in base["questions"]}
    with INVENTORY.open(encoding="utf-8", newline="") as fh:
        ids = [r["question_id"] for r in csv.DictReader(fh)
               if r["theme"] == "geography" and r["proposed_pool"] == "india"]
    questions = [dict(by_id[qid], preview_status="existing_unmodified") for qid in ids]
    questions += build_drafts(base)["questions"]
    if len({q["id"] for q in questions}) != len(questions):
        raise ValueError("Duplicate question identity")
    return {"questions": questions}


def check_preview(catalog):
    matcher = AnswerMatcher(catalog)
    reports = []
    for q in catalog["questions"]:
        if q["preview_status"] != "new_candidate":
            continue
        labels = [(a["id"], value) for a in q["answers"]
                  for value in [a["name"], *(v["text"] for v in a["aliases"])]]
        exact = 0
        for aid, label in labels:
            answer = matcher.validate(q["id"], label)
            exact += answer["status"] == "accepted" and answer["answer"]["id"] == aid
        negatives = NEGATIVES[q["id"]]
        false_accepts = [n for n in negatives if matcher.validate(q["id"], n)["status"] == "accepted"]
        fresh = sum(a["candidate_evidence"]["kind"] == "source_checked_candidate" for a in q["answers"])
        reports.append({"question_id": q["id"], "entries": len(q["answers"]),
                        "source_checked_entries": fresh, "inherited_entries": len(q["answers"])-fresh,
                        "known_input_regressions": len(labels), "direct_identity_matches": exact,
                        "negative_controls": len(negatives), "false_accepts": false_accepts})
    return {"questions": len(catalog["questions"]), "existing_unmodified": len(catalog["questions"])-len(reports),
            "new_candidate_prompts": len(reports), "new_candidate_memberships": sum(r["entries"] for r in reports),
            "drafts": reports, "active_import": False, "ranked": False, "human_reviewed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", action="store_true")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--question")
    parser.add_argument("--count", type=int, default=7)
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    catalog = build_preview()
    if not 1 <= args.count <= len(catalog["questions"]):
        parser.error("Invalid count")
    if args.summary:
        print(json.dumps(check_preview(catalog), indent=2))
    elif args.list:
        for q in catalog["questions"]:
            print(f"{q['id']}\t{q['preview_status']}\t{len(q['answers'])}\t{q['prompt']}")
    else:
        play(catalog, args.count, args.seed, args.question, theme="GEOGRAPHY")


if __name__ == "__main__":
    main()
