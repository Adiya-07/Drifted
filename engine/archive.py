"""Free, replayable past dives. Never writes daily rounds, picks or rarity votes.

Published dates use their actual frozen challenge. Unpublished dates since the
numbering origin have an explicitly labelled, separately frozen reconstruction
from the current planner and catalog. New replays of reconstructed dates may
use newer question versions while preserving the original question order and
all previously issued challenge IDs. Published dates are never revised.
"""
from datetime import date, timedelta
import json

from . import daily, estimates, rarity, reviews
from .match import AnswerMatcher

ORIGIN = date(2026, 12, 1)
PAGE_SIZE = 14
SCHEMA = """
CREATE TABLE IF NOT EXISTS archive_reconstructions (
    day TEXT PRIMARY KEY,
    digest TEXT NOT NULL UNIQUE,
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS archive_revisions (
    revision INTEGER PRIMARY KEY AUTOINCREMENT,
    day TEXT NOT NULL,
    digest TEXT NOT NULL UNIQUE,
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS archive_revisions_day ON archive_revisions(day, revision);
"""


def _earliest(connection, today):
    row = connection.execute(
        "SELECT MIN(day) AS day FROM daily_challenges WHERE day<?",
        (today.isoformat(),)).fetchone()
    return min(ORIGIN, date.fromisoformat(row["day"])) if row["day"] else ORIGIN


def _past(day, today):
    value = daily._parse_day(day)
    if value >= today:
        raise ValueError("Archive opens only after a daily closes")
    return value


def list_dates(db, *, before=None, now=None):
    today = daily._clock(now).date()
    cursor = today if before is None else min(today, daily._parse_day(before))
    with daily._connect(db) as connection:
        connection.executescript(SCHEMA)
        earliest = _earliest(connection, today)
        available = []
        if cursor > earliest:
            first = max(earliest, cursor - timedelta(days=min(PAGE_SIZE, cursor.toordinal()-1)))
            published = {r["day"] for r in connection.execute(
                "SELECT day FROM daily_challenges WHERE day>=? AND day<?",
                (first.isoformat(), cursor.isoformat()))}
            reconstructed = {r["day"] for r in connection.execute(
                "SELECT day FROM archive_reconstructions WHERE day>=? AND day<?",
                (first.isoformat(), cursor.isoformat()))}
            for i in range(1, (cursor-first).days + 1):
                day = (cursor-timedelta(days=i)).isoformat()
                if day in published:
                    source = "published"
                elif date.fromisoformat(day) >= ORIGIN:
                    source = "reconstructed" if day in reconstructed else "planned"
                else:
                    continue
                available.append({"date": day, "source": source})
            next_before = first.isoformat() if first > earliest else None
        else:
            next_before = None
    return {"dates": available, "earliest_date": earliest.isoformat(),
            "latest_date": (today-timedelta(days=1)).isoformat() if today > earliest else None,
            "next_before": next_before, "timezone": daily.TIMEZONE_NAME}


def _load(connection, day, challenge_id=None):
    challenge = daily._load_challenge(connection, day)
    if challenge:
        return challenge, "published"
    # A replay without a challenge ID opens the latest revision. An existing
    # replay continues to use its own exact frozen rules and rewards.
    if challenge_id is None:
        row = connection.execute(
            "SELECT * FROM archive_revisions WHERE day=? ORDER BY revision DESC LIMIT 1",
            (day.isoformat(),)).fetchone()
    else:
        row = connection.execute(
            "SELECT * FROM archive_revisions WHERE day=? AND digest=?",
            (day.isoformat(), challenge_id)).fetchone()
    if row is None:
        row = connection.execute("SELECT * FROM archive_reconstructions WHERE day=?",
                                 (day.isoformat(),)).fetchone()
    if row:
        if challenge_id is not None and row["digest"] != challenge_id:
            return None, None
        if rarity._digest(row["payload"]) != row["digest"]:
            raise ValueError("Archive integrity check failed")
        payload = json.loads(row["payload"])
        if payload["day"] != day.isoformat() or payload["policy"] != daily.DAILY_POLICY:
            raise ValueError("Archive integrity check failed")
        return {**payload, "challenge_id": row["digest"]}, "reconstructed"
    return None, None


def _freeze_slot(connection, catalog, qid):
    q = rarity._question(catalog, qid)
    frozen = rarity._freeze(connection, catalog, qid)
    slot = {"question_id": qid, "question_version": q["version"],
            "snapshot_id": frozen["snapshot_id"], "ranked": frozen["ranked"],
            "prompt": q["prompt"], "category": daily.question_category(q)}
    if frozen["sample_size"] < estimates.FULL_MEASURED_SAMPLE:
        tiers = estimates.for_question(q)
        if tiers:
            slot["recognition_estimates"] = {aid: estimates.receipt(tiers, aid) for aid in tiers}
            slot["reward_policy"] = estimates.CALIBRATION_POLICY
    return slot


def _reconstruct(connection, catalog, day, instant):
    if day < ORIGIN:
        raise ValueError("Archive date is unavailable")
    ids = daily._planned_questions(connection, catalog, day)
    slots = [_freeze_slot(connection, catalog, qid) for qid in ids]
    payload = {"day": day.isoformat(), "policy": daily.DAILY_POLICY,
               "timezone": daily.TIMEZONE_NAME, "question_duration_seconds": daily.QUESTION_DURATION,
               "slots": slots}
    encoded = rarity._json(payload)
    digest = rarity._digest(encoded)
    connection.execute("INSERT INTO archive_reconstructions VALUES(?,?,?,?)",
                       (day.isoformat(), digest, encoded, daily._stamp(instant)))
    return {**payload, "challenge_id": digest}


def _refresh_reconstruction(connection, catalog, challenge, instant):
    """Freeze a new revision only when a same-prompt catalog version increases.

    Leave the original base row, prior revisions and unchanged slot snapshots
    intact; a deployment rollback does not downgrade previously frozen replays.
    """
    questions = {q["id"]: q for q in catalog["questions"]}
    slots = []
    changed = False
    for slot in challenge["slots"]:
        q = questions.get(slot["question_id"])
        if q and q["version"] > slot["question_version"] and q["prompt"] == slot["prompt"]:
            slots.append(_freeze_slot(connection, catalog, q["id"]))
            changed = True
        else:
            slots.append(slot)
    if not changed:
        return challenge
    payload = {k: v for k, v in challenge.items() if k != "challenge_id"}
    payload["slots"] = slots
    encoded = rarity._json(payload)
    digest = rarity._digest(encoded)
    connection.execute(
        "INSERT INTO archive_revisions(day,digest,payload,created_at) VALUES(?,?,?,?)",
        (payload["day"], digest, encoded, daily._stamp(instant)))
    return {**payload, "challenge_id": digest}


def start(db, catalog, day, *, now=None):
    instant = daily._clock(now)
    day = _past(day, instant.date())
    with daily._connect(db) as connection:
        connection.executescript(SCHEMA)
        connection.execute("BEGIN IMMEDIATE")
        challenge, source = _load(connection, day)
        if challenge is None:
            challenge = _reconstruct(connection, catalog, day, instant)
            source = "reconstructed"
        elif source == "reconstructed":
            challenge = _refresh_reconstruction(connection, catalog, challenge, instant)
        questions = [daily._active_question(connection, challenge, position)
                     for position in range(1, len(challenge["slots"])+1)]
    return {"date": day.isoformat(), "source": source, "challenge_id": challenge["challenge_id"],
            "question_duration_seconds": daily.QUESTION_DURATION, "questions": questions}


def _slot(connection, day, challenge_id, position):
    challenge, _ = _load(connection, day, challenge_id)
    if challenge is None or challenge["challenge_id"] != challenge_id:
        raise ValueError("Open this archive dive first")
    if type(position) is not int or not 1 <= position <= len(challenge["slots"]):
        raise ValueError("Question position is outside this challenge")
    return daily._slot(connection, challenge, position)


def check(db, day, challenge_id, position, answer, *, locale="en", now=None):
    day = _past(day, daily._clock(now).date())
    with daily._connect(db) as connection:
        connection.executescript(SCHEMA)
        slot, payload, q = _slot(connection, day, challenge_id, position)
        match = AnswerMatcher(payload["catalog"]).validate(q["id"], answer)
        if match["status"] != "accepted":
            return {"match": match}
        aid = match["answer"]["id"]
        measured = rarity.score(payload["counts"][aid], sum(payload["counts"].values()), locale=locale)
        editorial = slot.get("recognition_estimates", {}).get(aid)
        estimate = editorial if measured["points"] is None else None
        calibrated = (estimates.calibrated_receipt(measured, editorial)
                      if slot.get("reward_policy") == estimates.CALIBRATION_POLICY else None)
        return {"match": match, "rarity": measured, "estimated_rarity": estimate,
                "game_rarity": calibrated, **daily.game_reward("accepted", measured, estimate, calibrated)}


def report(db, reviews_db, day, challenge_id, position, answer, *, source="", note="", now=None):
    day = _past(day, daily._clock(now).date())
    with daily._connect(db) as connection:
        connection.executescript(SCHEMA)
        _, payload, q = _slot(connection, day, challenge_id, position)
        if AnswerMatcher(payload["catalog"]).validate(q["id"], answer)["status"] not in {
            "not_found", "confirm", "ambiguous"
        }:
            raise ValueError("Only unresolved, valid answers can be reported")
    return reviews.submit(reviews_db, payload["catalog"], q["id"], answer, source=source, note=note)
