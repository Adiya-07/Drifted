"""Read-only audit of a local game database, with no participant data exported.

Run on a backup or stopped server: python -m tools.archive_audit path/to/game.sqlite3
Checks published snapshots and stored daily pick receipts. Does not reconstruct
missing historical days, write votes, or try to recover unrecorded raw inputs.
"""
import argparse
from contextlib import closing
from datetime import date
import hashlib
import json
from pathlib import Path
import sqlite3

from engine import daily, estimates, rarity
from engine.match import AnswerMatcher


def digest(value):
    return hashlib.sha256(rarity._json(value).encode("utf-8")).hexdigest()


def audit(db):
    path = Path(db).resolve(strict=True)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as con:
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA query_only=ON")
        con.execute("BEGIN")
        return audit_connection(con)


def audit_connection(con):
    dates = [r["day"] for r in con.execute("SELECT day FROM daily_challenges ORDER BY day")]
    reports = []
    errors = []
    for day in dates:
        challenge = daily._load_challenge(con, date.fromisoformat(day))
        slots = {}
        for position in range(1, len(challenge["slots"]) + 1):
            slot, payload, q = daily._slot(con, challenge, position)
            counts = payload["counts"]
            total = sum(counts.values())
            matcher = AnswerMatcher(payload["catalog"])
            rewards = {}
            for answer in q["answers"]:
                aid = answer["id"]
                result = matcher.validate(q["id"], answer["name"])
                # Some legacy snapshots may have canonical alias collisions:
                # retain the observed status in the checksum rather than
                # pretending that the canonical is unconditionally accepted.
                identity = result.get("answer", {}).get("id")
                measured = rarity.score(counts[aid], total, locale="mixed")
                editorial = slot.get("recognition_estimates", {}).get(aid)
                estimate = editorial if measured["points"] is None else None
                calibrated = (estimates.calibrated_receipt(measured, editorial)
                              if slot.get("reward_policy") == estimates.CALIBRATION_POLICY else None)
                rewards[aid] = {"match": result["status"], "identity": identity,
                                "rarity": {k: measured[k] for k in ("policy_id", "tier_id", "points", "count", "sample_size")},
                                "estimated_rarity": estimate, "game_rarity": calibrated,
                                "reward": daily.game_reward("accepted", measured, estimate, calibrated)}
            slots[position] = (slot, rewards)
        checked = accepted = 0
        total_game = total_measured = 0
        for pick in con.execute("SELECT position,outcome,receipt FROM daily_picks WHERE day=?", (day,)):
            checked += 1
            position, outcome = pick["position"], pick["outcome"]
            receipt = json.loads(pick["receipt"])
            if position not in slots:
                errors.append({"day": day, "position": position, "reason": "invalid_position"})
                continue
            slot, rewards = slots[position]
            if outcome != "accepted":
                if (outcome != "passed" or receipt.get("status") not in {"passed", "timed_out"}
                    or receipt.get("points") != (0 if slot["ranked"] else None)):
                    errors.append({"day": day, "position": position, "reason": "invalid_pass_receipt"})
                continue
            accepted += 1
            aid = receipt.get("answer", {}).get("id")
            expected = rewards.get(aid)
            if expected is None:
                errors.append({"day": day, "position": position, "reason": "unknown_answer_id"})
                continue
            stored = receipt.get("rarity", {})
            reward_fields = {k: stored.get(k) for k in expected["rarity"]}
            actual_reward = daily.game_reward("accepted", stored, receipt.get("estimated_rarity"),
                                              receipt.get("game_rarity"))
            if (receipt.get("snapshot_id") != slot["snapshot_id"]
                or receipt.get("question_id") != slot["question_id"]
                or receipt.get("question_version") != slot["question_version"]
                or receipt.get("status") != "accepted"
                or reward_fields != expected["rarity"]
                or receipt.get("estimated_rarity") != expected["estimated_rarity"]
                or receipt.get("game_rarity") != expected["game_rarity"]
                or actual_reward != expected["reward"]):
                errors.append({"day": day, "position": position, "reason": "receipt_mismatch"})
            total_measured += expected["rarity"]["points"] or 0
            total_game += expected["reward"]["game_points"]
        reports.append({"day": day, "challenge_id": challenge["challenge_id"],
                        "policy": challenge["policy"], "slots": len(slots),
                        "canonical_rewards": sum(len(r) for _, r in slots.values()),
                        "score_map_sha256": digest([[pos, slot["snapshot_id"], rewards]
                                                    for pos, (slot, rewards) in slots.items()]),
                        "picks_checked": checked, "accepted_picks": accepted,
                        "recomputed_measured_points": total_measured,
                        "recomputed_game_points": total_game if challenge["policy"] == daily.DAILY_POLICY else None})
    return {"published_challenges": len(dates), "days": reports, "receipt_errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db", type=Path)
    args = parser.parse_args()
    result = audit(args.db)
    print(json.dumps(result, indent=2))
    return int(bool(result["receipt_errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
