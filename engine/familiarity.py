"""Explore-only priors. Signal vectors are bound to ordered catalog identities."""
from collections import Counter
from functools import lru_cache
import hashlib
import json
from pathlib import Path

from .rarity import TIER_IDS

POLICY = "explore-familiarity-v1"
ROOT = Path(__file__).with_name("explore_signals")


class ExploreTiers(dict):
    """Keeps the receipt policy distinct from the daily editorial policy."""


def fingerprint(question):
    payload = [question["id"], question["version"], question["prompt"],
               [[a["id"], a["name"]] for a in question["answers"]]]
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def rank(values):
    """Midrank within a question. Ties get the same reward, including zero links."""
    counts = Counter(x for x in values if x is not None)
    n = sum(counts.values())
    above = 0
    tiers = {None: "rare"}  # Uncommon, no evidence for a jackpot
    for x in sorted(counts, reverse=True):
        percentile = (above + (counts[x] - 1) / 2) / max(1, n - 1)
        tiers[x] = TIER_IDS[sum(percentile >= bound for bound in (.05, .20, .50, .85))] if n >= 5 and len(counts) > 1 else "rare"
        above += counts[x]
    return [tiers[x] for x in values]


@lru_cache(maxsize=1)
def snapshot():
    rows = {}
    for path in sorted(ROOT.glob("signals-*.json")):
        part = json.loads(path.read_text(encoding="utf8"))
        if rows.keys() & part.keys():
            raise ValueError("Duplicate Explore signals")
        rows.update(part)
    return rows


@lru_cache(maxsize=1)
def overrides():
    return json.loads((ROOT / "editorial.json").read_text(encoding="utf8"))


@lru_cache(maxsize=512)
def ranked(qid, digest):
    record = snapshot()[qid]
    if record["digest"] != digest:
        return ()
    return tuple(rank(record["values"]))


def resolve(question, legacy):
    qid = question["id"]
    if qid not in snapshot():
        return {}
    tiers = ranked(qid, fingerprint(question))
    if not tiers or len(tiers) != len(question["answers"]):
        return {}
    edits = overrides().get(qid, {})
    return ExploreTiers((a["id"], edits.get(a["name"], legacy.get(a["id"], tier)))
                        for a, tier in zip(question["answers"], tiers))
