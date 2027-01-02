"""Offline Explore rotation and bank review. No guest state or Daily reservations."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
from random import Random

from engine import casual_global, explore_review, pools, practice
from engine.catalog import normalize
from engine.explore_challenges import SCENARIOS
from tools.global_audit import runtime_catalog


def rotation(rows, dives=100):
    """Simulate one returning guest per lane with repeatable tie-breaking."""
    history = {}
    rng = Random(18)
    by_id = {q["id"]: q for q in rows}
    ordinary = {k for k, q in by_id.items() if not q.get("parent_questions")}
    previous = set()
    totals = Counter()
    family_count = len({practice.question_family(q) for q in rows})
    for turn in range(1, dives + 1):
        ids = practice.rotating_questions(rows, mixed=False, seen=history, rng=rng)
        families = {practice.question_family(by_id[k]) for k in ids}
        totals["slots"] += len(ids)
        totals["duplicates"] += len(ids) - len(set(ids))
        totals["adjacent_repeats"] += len(previous.intersection(ids))
        totals["family_repeats"] += len(ids) - len(families)
        totals["beyond_family_floor"] += min(len(ids), family_count) - len(families)
        totals["missed_fresh"] += max(0, min(len(ids), len(ordinary - history.keys()))
                                      - len(set(ids) - history.keys()))
        previous = set(ids)
        history.update(dict.fromkeys(ids, turn))
    return dict(totals, questions=len(rows), distinct=len(history))


def audit_menu(rows, dives=100):
    themes = defaultdict(list)
    prompts = defaultdict(list)
    banks = {}
    for q in rows:
        themes[practice.theme_for(q)].append(q)
        prompts[normalize(q.get("practice_prompt") or SCENARIOS.get(q["id"], q["prompt"]))].append(q["id"])
        banks[q["id"]] = {normalize(a["name"]) for a in q["answers"]}
    overlap = []
    for left, right in combinations(banks, 2):
        a, b = banks[left], banks[right]
        if not a or not b or min(len(a), len(b))*2 < max(len(a), len(b)):
            continue
        shared = len(a & b)
        union = len(a) + len(b) - shared
        if 2*shared >= union:
            overlap.append([left, right, round(shared/union, 3)])
    return dict(questions=len(rows), duplicate_prompts=[v for v in prompts.values() if len(v)>1],
                overlapping_banks=overlap, small_banks={k:len(v) for k,v in banks.items() if len(v)<20},
                lanes={k:rotation(v, dives) for k,v in themes.items()})


def audit(catalog, mapping):
    result = {}
    for pool in pools.MODES:
        rows = explore_review.active(pools.select(catalog["questions"], pool, mapping))
        if pool == "global":
            rows = list(casual_global.playable(rows, mapping))
        if any(q["id"] == "bulk-music-genres" for q in rows):
            rows = [q for q in rows if q["id"] != "p4-music-genres"]
        result[pool] = audit_menu(rows)
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--beta-data", type=Path, default=Path("build/beta/data"))
    print(json.dumps(audit(*runtime_catalog(parser.parse_args().beta_data)), indent=2))
