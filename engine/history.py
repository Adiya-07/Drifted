"""Guest-private daily dive history derived from frozen scorecards.

Practice never writes daily rounds. There is no second player score ledger
and no retroactive rarity recalculation. Only completed rounds are returned.
"""
from __future__ import annotations

from . import daily, rarity

DEFAULT_LIMIT = 14
MAX_LIMIT = 30


def _slot(result):
    outcome = result["outcome"]
    if outcome != "accepted":
        return {"outcome": outcome, "tier": None, "basis": "none"}
    basis = result.get("points_basis")
    if basis == "blended":
        tier = result["game_rarity"]["tier_id"]
    elif basis == "estimate":
        tier = result["estimated_rarity"]["tier_id"]
    elif basis == "starter":
        tier = None
    elif result["rarity"]["points"] is not None:
        basis, tier = "rarity", result["rarity"]["tier_id"]
    else:
        basis, tier = "none", None
    if tier is not None and tier not in rarity.TIER_IDS:
        raise ValueError("Invalid history reward tier")
    return {"outcome": outcome, "tier": tier, "basis": basis}


def _entry(card):
    # Match the existing result.mjs score presentation, including historical
    # partially ranked and wholly unranked scorecards. No answer is re-scored.
    if "game_score" in card:
        score, kind = card["game_score"], "game"
    elif card["total_points"] is None:
        score, kind = None, "legacy_unranked"
    else:
        score = card["total_points"] // 10
        kind = ("legacy_measured" if card["ranked_questions"] == card["question_count"]
                else "legacy_partial")
    slots = [_slot(item) for item in card["results"]]
    return {
        "date": card["date"], "score": score, "depth_m": None if score is None else score * 10,
        "score_kind": kind, "question_count": card["question_count"],
        "accepted": card["accepted"], "passed": card["passed"], "timed_out": card["timed_out"],
        "slots": slots,
    }


def history(db, participant, *, limit=DEFAULT_LIMIT, before=None, now=None):
    """Return all-time personal statistics plus a bounded newest-first page.

    The exclusive date cursor never changes lifetime statistics. The existing
    timeout finalizer may settle expired windows, but history cannot start a
    round, open a question, grant an answer, or create a rarity observation.
    """
    if type(limit) is not int or not 1 <= limit <= MAX_LIMIT:
        raise ValueError("Invalid history limit")
    cursor = daily._parse_day(before) if before is not None else None
    key = rarity._participant(participant)
    instant = daily._clock(now)
    day = instant.date()
    with daily._connect(db) as connection:
        connection.execute("BEGIN IMMEDIATE")
        rows = daily._completed_rounds(connection, key, instant)
        streak = daily._streak_summary(rows, day)
        entries = []
        for row in rows:
            round_day = daily._parse_day(row["day"])
            challenge = daily._load_challenge(connection, round_day)
            if challenge is None:
                raise ValueError("Missing completed challenge")
            card = daily._card(connection, challenge, round_day, key, "en", instant)
            if card["status"] != "completed":
                raise ValueError("Incomplete history round")
            entries.append(_entry(card))

    scored = [entry for entry in entries if entry["depth_m"] is not None]
    deepest = max(scored, key=lambda entry: entry["depth_m"], default=None)
    trench = [slot for entry in entries for slot in entry["slots"] if slot["tier"] == "kodi"]
    measured = sum(slot["basis"] == "rarity" for slot in trench)
    eligible = [entry for entry in reversed(entries) if cursor is None or entry["date"] < cursor.isoformat()]
    page = eligible[:limit]
    return {
        "date": day.isoformat(), "timezone": daily.TIMEZONE_NAME,
        "stats": {
            **{k: streak[k] for k in ("current_streak", "best_streak", "completed_rounds",
                                     "qualifying_days", "last_qualifying_day")},
            "deepest_depth_m": deepest["depth_m"] if deepest else None,
            "deepest_date": deepest["date"] if deepest else None,
            "scored_rounds": len(scored), "accepted_answers": sum(e["accepted"] for e in entries),
            "trench_answers": len(trench), "measured_trench_answers": measured,
            "provisional_trench_answers": len(trench) - measured,
        },
        "dives": page,
        "next_before": page[-1]["date"] if len(eligible) > limit else None,
    }
