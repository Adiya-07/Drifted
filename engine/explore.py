"""Small, guest-private examples from expired daily challenge snapshots."""
from . import daily, estimates, rarity


def explore(db, participant, date, *, now=None):
    day = daily._parse_day(date)
    instant = daily._clock(now)
    if day >= instant.date():
        raise ValueError("Answer exploration opens after the daily closes")
    key = rarity._participant(participant)
    with daily._connect(db) as connection:
        connection.execute("BEGIN IMMEDIATE")
        challenge = daily._load_challenge(connection, day)
        if challenge is None or daily._round(connection, day, key) is None:
            raise ValueError("Completed dive not found")
        daily._expire(connection, challenge, day, key, instant)
        card = daily._card(connection, challenge, day, key, "en", instant)
        if card["status"] != "completed":
            raise ValueError("Completed dive not found")
        questions = []
        for result in card["results"]:
            slot, payload, question = daily._slot(connection, challenge, result["position"])
            counts = payload["counts"]
            total = sum(counts.values())
            chosen = result.get("answer", {}).get("id")
            groups = {}
            for answer in question["answers"]:
                aid = answer["id"]
                if aid == chosen:
                    continue
                measured = rarity.score(counts[aid], total, locale="en")
                estimate = slot.get("recognition_estimates", {}).get(aid)
                calibrated = (estimates.calibrated_receipt(measured, estimate)
                              if slot.get("reward_policy") == estimates.CALIBRATION_POLICY else None)
                if calibrated is not None:
                    tier, basis = calibrated["tier_id"], "blended"
                elif measured["points"] is not None:
                    tier, basis = measured["tier_id"], "rarity"
                elif estimate is not None:
                    tier, basis = estimate["tier_id"], "estimate"
                else:
                    tier, basis = None, "unranked"
                # Stable sample, independent of current votes and catalog updates.
                rank = rarity._digest(day.isoformat() + ":" + aid)
                groups.setdefault(tier, []).append((rank, {"name": answer["name"], "tier": tier, "basis": basis}))
            examples = []
            for tier in (*rarity.TIER_IDS, None):
                options = groups.get(tier, [])
                if options:
                    examples.append(min(options, key=lambda x: x[0])[1])
            questions.append({"position": result["position"], "prompt": question["prompt"],
                              "your_answer": result.get("answer", {}).get("name"),
                              "outcome": result["outcome"], "examples": examples})
        return {"date": day.isoformat(), "questions": questions}
