"""Provisional game-balancing tiers, separate from observed rarity counts."""
from functools import lru_cache
import json
from pathlib import Path

from . import rarity, familiarity

POLICY_ID = "editorial-recognition-v2"
POINTS = {tier: points for tier, _, points in rarity.TIERS}

@lru_cache(maxsize=1)
def _load():
    data = json.loads(Path(__file__).with_name("rarity_estimates.json").read_text(encoding="utf-8"))
    if data["policy_id"] != POLICY_ID:
        raise ValueError("Unsupported recognition estimate policy")
    return data["questions"]

def for_question(question):
    # Expanded beta prompts and generated Explore challenges carry
    # provisional estimates separately from observed counts.
    if (question.get("expanded_beta") or question["id"].startswith(("challenge-", "global12-"))) and "explore_tiers" in question:
        return familiarity.ExploreTiers(question["explore_tiers"])
    entry = _load().get(question["id"])
    if entry is None or entry["question_version"] != question["version"]:
        return familiarity.resolve(question, entry["tiers"] if entry else {})
    return {a["id"]: entry["tiers"][a["id"]] for a in question["answers"]
            if entry["tiers"].get(a["id"]) in POINTS}

def receipt(tiers, answer_id):
    tier = tiers.get(answer_id)
    if tier is None:
        return None
    policy = familiarity.POLICY if isinstance(tiers, familiarity.ExploreTiers) else POLICY_ID
    return {"policy_id": policy, "tier_id": tier, "points": POINTS[tier]}

# Game balancing is separate from the observed Wilson statistic. A gradual
# score-space blend preserves uncertainty and uses the measured tier alone once
# the sample reaches 700. No fabricated counts or probabilities are introduced.
CALIBRATION_POLICY = "game-calibration-v1"
FULL_MEASURED_SAMPLE = 700

def calibrated_receipt(measured, estimate):
    """Return the provisional game tier during the 100–699 sample transition.

    Snap to the nearest existing reward tier, ties toward the higher reward.
    Wilson counts and tier are kept unchanged in the original receipt.
    """
    if estimate is None or measured is None or measured.get("points") is None:
        return None
    total = measured["sample_size"]
    if not rarity.MIN_SAMPLE <= total < FULL_MEASURED_SAMPLE:
        return None
    span = FULL_MEASURED_SAMPLE - rarity.MIN_SAMPLE
    measured_weight = total - rarity.MIN_SAMPLE
    weighted = (span - measured_weight)*estimate["points"] + measured_weight*measured["points"]
    tier = min(POINTS, key=lambda k:(abs(POINTS[k]*span-weighted),-POINTS[k]))
    return {"policy_id":CALIBRATION_POLICY,"tier_id":tier,"points":POINTS[tier],
            "editorial_tier":estimate["tier_id"],"measured_weight":measured_weight/span}
