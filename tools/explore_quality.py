"""Audit the isolated Phase 11 beta with frozen editorial regression examples."""
import argparse
from collections import Counter
import json
from pathlib import Path
from time import perf_counter

from engine import estimates, explore_aliases, explore_challenges, explore_match, pools
from engine.catalog import build_catalog
from engine.match import AnswerMatcher

# Positive controls preserve past reports and exercise common misspellings.
# None means no direct acceptance; uncertain suggestions remain advisory.
CASES = (
    ("p4-pulses", "kollu parupu", "Horse gram"),
    ("p4-pulses", "ulavalu", "Horse gram"),
    ("p4-pulses", "muthira", "Horse gram"),
    ("p4-pulses", "kolu parupu", "Horse gram"),
    ("p4-pulses", "paasi parup", "Moong dal"),
    ("p4-pulses", "pasi parup", "Moong dal"),
    ("p4-pulses", "thovaram paruppu", "Pigeon pea"),
    ("p4-pulses", "kollu rasam", None),
    ("p4-pulses", "ice cream", None),
    ("p42-south-payasam", "paasi parupu", "Parippu payasam"),
    ("p42-south-payasam", "paasi parup payasam", "Parippu payasam"),
    ("p42-south-payasam", "pasi parupp payasam", "Parippu payasam"),
    ("p42-south-payasam", "sambar", None),
    ("casual-kitchen", "onion cutter", "Vegetable chopper"),
    ("casual-kitchen", "television", None),
    ("casual-vehicles", "unicycle", "Unicycle"),
    ("casual-indian-snacks", "thattu vada set", "Thattu Vadai Set"),
    ("casual-fruits", "koyya palam", "Guava"),
    ("casual-fruits", "pala palam", "Jackfruit"),
    ("casual-fruits", "vilaam pazham", "Wood apple"),
    ("casual-fruits", "seetha palam", "Custard apple"),
    ("casual-fruits", "bridge", None),
    ("casual-vegetables", "murungaikai", "Drumstick"),
    ("casual-vegetables", "sorakai", "Bottle gourd"),
    ("casual-vegetables", "paagarkai", "Bitter gourd"),
    ("casual-vegetables", "podalankai", "Snake gourd"),
    ("casual-vegetables", "poosanikkai", "Ash gourd"),
    ("casual-vegetables", "door", None),
    ("casual-spices-herbs", "siragam", "Cumin"),
    ("casual-spices-herbs", "vendayam", "Fenugreek"),
    ("casual-spices-herbs", "karivepilai", "Curry leaves"),
    ("casual-spices-herbs", "cricket", None),
    ("p7-fabrics", "jute", "Jute"),
    ("p7-fabrics", "synthetic", "Synthetic fabric"),
    ("p7-fabrics", "mixed", "Mixed fabric"),
    ("p7-fabrics", "apple", None),
    ("p41-south-singers", "Paal Dabba", "Paal Dabba"),
    ("p41-south-singers", "Asal Kolaru", "Asal Kolaar"),
    ("p41-south-singers", "watermelon", None),
    ("religion-tamil-temples", "meenachi amman temple", "Meenakshi Amman Temple"),
    ("religion-tamil-temples", "meenatchi amman temple", "Meenakshi Amman Temple"),
    ("religion-tamil-temples", "temple", None),
    ("culture-mosques", "Kabuli Bagh Mosque Panipat", "Kabuli Bagh Mosque Panipat"),
    ("bulk-world-films", "florblezqx", None),
    ("bulk-music-singers", "Arijit Singh", "Arijit Singh"),
    ("bulk-music-singers", "Taylor Swift", "Taylor Swift"),
    ("bulk-music-singers", "taylor swft", "Taylor Swift"),
    ("bulk-music-singers", "gibberishzzxx", None),
)


def outcome(result, expected):
    if expected is None:
        return "false_accept" if result["status"] == "accepted" else "no_direct_accept"
    if result.get("answer", {}).get("name") == expected:
        return "accepted"
    if result["status"]=="accepted":
        return "wrong_identity"
    if any(a["name"]==expected for a in result.get("candidates", [])):
        return "suggested"
    return "missed"


def audit(data):
    catalog = build_catalog(data)
    by_id = {q["id"]:q for q in catalog["questions"]}
    baseline, changes = {}, []
    for qid, raw, expected in CASES:
        if qid not in by_id:
            raise ValueError("Use a combined beta build")
        if qid not in baseline:
            baseline[qid] = AnswerMatcher({"questions":[by_id[qid]]})
        changes.append([qid,raw,expected,outcome(baseline[qid].validate(qid,raw),expected)])
    del baseline
    added = explore_aliases.apply(catalog)
    mapping = explore_challenges.extend(catalog, pools.load(data, catalog))
    explore_match.attach(catalog)
    before, after = Counter(), Counter()
    regressions = []
    for qid,raw,expected,old in changes:
        new = outcome(catalog["_explore_matcher"](qid).validate(qid,raw),expected)
        before[old] += 1
        after[new] += 1
        if new in ("false_accept","wrong_identity") or old in ("accepted","suggested") and new == "missed":
            regressions.append((qid,raw,old,new))
        if new == "missed":
            print(f"Known gap: {qid} {raw}", flush=True)
    cards = {}
    for q in catalog["questions"]:
        if not q.get("parent_questions"):
            continue
        matcher = AnswerMatcher({"questions":[q]})
        tiers = estimates.for_question(q)
        reachable = set()
        for a in q["answers"]:
            if tiers[a["id"]] in reachable:
                continue
            result = matcher.validate(q["id"],a["name"])
            if result.get("answer",{}).get("id") == a["id"]:
                reachable.add(tiers[a["id"]])
        if reachable != set(estimates.POINTS):
            regressions.append((q["id"],"unreachable tier"))
        cards[q["id"]] = len(q["answers"])
    if len(cards) != len(explore_challenges.RULES):
        regressions.append(("challenge inventory",len(cards),len(explore_challenges.RULES)))
    q = by_id["bulk-world-films"]
    old = AnswerMatcher({"questions":[q]})
    new = explore_match.ExploreMatcher(q)
    probes = ["Ttitanic", "Incepton", "florblezqx"]
    elapsed = {}
    for label, matcher in (("legacy",old),("explore",new)):
        start = perf_counter()
        results = [matcher.validate(q["id"],raw) for raw in probes]
        elapsed[label] = round((perf_counter()-start)*1000,1)
        if label == "legacy":
            reference = results
        elif results != reference:
            regressions.append(("large bank","legacy suggestion disagreement"))
    report = dict(cases=len(CASES), baseline=dict(before), revised=dict(after),
                  alias_additions=added, challenge_prompts=len(cards),
                  challenge_memberships=sum(cards.values()), total_questions=len(mapping),
                  scenario_prompts=len(explore_challenges.SCENARIOS),
                  queries=probes, elapsed_ms=elapsed, regressions=regressions)
    print(json.dumps(report,indent=2))
    if regressions:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("build/beta/data"))
    audit(parser.parse_args().data)
