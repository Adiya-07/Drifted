"""Stage India-specific food candidates from the existing CC0 dish export.

No live question changes; descriptions are hints, not evidence of definitive
eligibility. Generated romanizations and popularity proxies are not imported.
"""
from __future__ import annotations
from collections import Counter
from pathlib import Path
import argparse
import json
import re

from engine.catalog import normalize
from tools.india_source_collect import QID, LANGS, sha, clean, collision_summary, write_pack

INDIA = re.compile(r"\b(?:india|indian|tamil(?: nadu)?|kerala|telugu|andhra(?: pradesh)?|telangana|karnataka|kannada|punjab(?:i)?|gujarat(?:i)?|rajasthan(?:i)?|maharashtra|marathi|bengal(?:i)?|odisha|odia|goa(?:n)?|assam(?:ese)?|bihar(?:i)?|kashmir(?:i)?|sikkim(?:ese)?|manipur(?:i)?|uttar pradesh|madhya pradesh|uttarakhand|chhattisgarh|jharkhand|haryana|himachal pradesh|nagaland|meghalaya|mizoram|tripura|arunachal pradesh)\b", re.I)
WEST_INDIES = re.compile(r"\b(?:west indian|west indies|caribbean)\b", re.I)
# Candidate prompt scopes, not approved new questions. A text hint is not
# sufficient for eligibility, and no question is padded to reach a quota.
HINTS = {
    "india-street-food": ("Name a street food commonly eaten in India.", r"street[ -]food|fast food|chaat"),
    "india-drinks": ("Name a traditional drink from India.", r"\b(?:drink|beverage|tea|lassi|sherbet|juice)\b"),
    "india-lentil-dishes": ("Name an Indian dish made with lentils or pulses.", r"\b(?:lentils?|pulses?|gram|beans?|chickpeas?|dal|dhal)\b"),
    "india-potato-dishes": ("Name an Indian dish made with potatoes.", r"\b(?:potatoes?|aloo|alu|batata)\b"),
    "india-paneer-dishes": ("Name an Indian dish made with paneer.", r"\bpaneer\b"),
    "india-coconut-dishes": ("Name an Indian dish made with coconut.", r"\bcoconut\b"),
    "india-chicken-dishes": ("Name an Indian chicken dish.", r"\b(?:chicken|murgh)\b"),
    "india-fish-dishes": ("Name an Indian dish made with fish.", r"\b(?:fish|seafood)\b"),
    "india-mutton-dishes": ("Name an Indian dish made with mutton or goat.", r"\b(?:mutton|goat|lamb)\b"),
    "india-milk-sweets": ("Name an Indian sweet made mainly with milk or milk solids.", r"\b(?:milk|dairy|khoya|khoa|chhena|paneer)\b"),
    "india-fried-food": ("Name a fried Indian dish.", r"\b(?:fried|fritters?|deep.fried)\b"),
    "india-steamed-food": ("Name a steamed Indian dish.", r"\bsteam(?:ed|ing)?\b"),
    "india-fermented-food": ("Name a fermented Indian food.", r"\bferment(?:ed|ation|ing)?\b"),
    "india-chaat": ("Name a variety of Indian chaat.", r"\bchaat\b"),
    "india-punjab-food": ("Name a dish associated with Punjabi cuisine.", r"\bpunjab(?:i)?\b"),
    "india-gujarat-food": ("Name a dish associated with Gujarati cuisine.", r"\bgujarat(?:i)?\b"),
    "india-bengal-food": ("Name a dish associated with Bengali cuisine.", r"\bbengal(?:i)?\b"),
    "india-maharashtra-food": ("Name a dish associated with Maharashtrian cuisine.", r"\b(?:maharashtra(?:n)?|marathi|mumbai|pune)\b"),
    "india-rajasthan-food": ("Name a dish associated with Rajasthani cuisine.", r"\brajasthan(?:i)?\b"),
    "india-kashmir-food": ("Name a dish associated with Kashmiri cuisine.", r"\bkashmir(?:i)?\b"),
    "india-goa-food": ("Name a dish associated with Goan cuisine.", r"\bgoa(?:n)?\b"),
    "india-odisha-food": ("Name a dish associated with Odia cuisine.", r"\b(?:odisha|orissa|odia|oriya)\b"),
    "india-assam-food": ("Name a dish associated with Assamese cuisine.", r"\bassam(?:ese)?\b"),
    "india-karnataka-food": ("Name a dish associated with Karnataka's cuisine.", r"\b(?:karnataka|kannada|mysore|mysuru|bengaluru|bangalore)\b"),
}
COMPILED = {qid: re.compile(pattern, re.I) for qid, (_, pattern) in HINTS.items()}


def collect(path):
    raw = path.read_bytes()
    found = []
    seen = set()
    skipped_ambiguous = 0
    counts = Counter()
    for line in raw.decode("utf-8-sig").splitlines():
        if not line.strip():
            continue
        e = json.loads(line)
        qid = e.get("id", "").removeprefix("wd:")
        if (not QID.fullmatch(qid) or qid in seen or e.get("id") != "wd:" + qid
                or e.get("source") != "Wikidata (CC0)" or e.get("category") != "dishes"
                or e.get("verified") is not False or not normalize(clean(e.get("canonical")))):
            raise ValueError(f"Unexpected dish record: {qid}")
        if e.get("source_url") != f"https://www.wikidata.org/wiki/{qid}":
            raise ValueError("Dish source URL is missing or invalid")
        seen.add(qid)
        desc = clean(e.get("description_en"))
        if not INDIA.search(desc):
            continue
        if WEST_INDIES.search(desc):
            skipped_ambiguous += 1
            continue
        labels = {"en": clean(e["canonical"])}
        aliases = {"en": sorted({clean(a) for a in e.get("aliases_en", []) if normalize(clean(a))})}
        for lang in LANGS[1:]:
            items = [clean(v) for v in e.get("native", {}).get(lang, []) if normalize(clean(v))]
            if items:
                labels[lang] = items[0]
                if len(items) > 1:
                    aliases[lang] = sorted(set(items[1:]))
        # The description provides a scope hint; the label can suggest
        # additional review targets, but neither constitutes approval.
        text = labels["en"] + " " + desc
        hints = sorted(qid for qid, pattern in COMPILED.items() if pattern.search(text))
        counts.update(hints)
        found.append({"entity_id": "wd:" + qid, "theme": "food", "recipe": "india-dish-description-hints",
                      "canonical": labels["en"], "labels": labels, "aliases": aliases,
                      "source_url": e["source_url"], "source_license": "CC0",
                      "source_description_hint": desc, "proposed_question_ids": hints,
                      "review_status": "candidate_unreviewed"})
    report = {"source": "User-supplied Wikidata CC0 dish export", "input_filename": path.name,
              "input_sha256": sha(raw), "input_entities": len(seen), "exported_candidates": len(found),
              "west_indies_or_caribbean_hints_excluded": skipped_ambiguous, "license": "CC0",
              "question_hints": [{"question_id": qid, "prompt": prompt, "candidate_count": counts[qid],
                                   "status": "candidate_scope_not_reviewed"}
                                  for qid, (prompt, _) in HINTS.items()],
              "note": "Description/label keyword hints; not verified Indian origin or actual accepted answers. "
                      "Shared South Asian dishes, ingredients, generic categories, vessels and misleading labels require review. "
                      "No generated transliterations, sitelink rarity, or automatic promotion.",
              **collision_summary(found)}
    return found, report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    data = (Path(__file__).resolve().parents[1] / "data").resolve()
    if out == data or data in out.parents:
        p.error("Write candidate packs outside live data")
    print(json.dumps(write_pack(out, *collect(a.input)), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
