"""Provisional game-balancing tiers, separate from observed rarity counts."""
from functools import lru_cache
import json
from pathlib import Path

from . import rarity

POLICY_ID = "editorial-recognition-v1"
POINTS = {tier: points for tier, _, points in rarity.TIERS}

@lru_cache(maxsize=1)
def _load():
    data = json.loads(Path(__file__).with_name("rarity_estimates.json").read_text(encoding="utf-8"))
    if data["policy_id"] != POLICY_ID:
        raise ValueError("Unsupported recognition estimate policy")
    return data["questions"]

def for_question(question):
    entry = _load().get(question["id"])
    if entry is None or entry["question_version"] != question["version"]:
        return {}
    return {a["id"]: entry["tiers"][a["id"]] for a in question["answers"]
            if entry["tiers"].get(a["id"]) in POINTS}

def receipt(tiers, answer_id):
    tier = tiers.get(answer_id)
    if tier is None:
        return None
    return {"policy_id": POLICY_ID, "tier_id": tier, "points": POINTS[tier]}
