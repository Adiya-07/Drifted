"""Read-only practice against live catalog prompts excluded from today's daily.

Practice never creates a rarity snapshot, daily round, streak, or observation.
Its game points are local to practice, and never count toward daily results.
"""
from random import SystemRandom

from . import daily, rarity, estimates
from .match import AnswerMatcher


def _available(db, catalog, now):
    instant = daily._clock(now)
    with daily._connect(db) as connection:
        challenge = daily._load_challenge(connection, instant.date())
        excluded = ({slot["question_id"] for slot in challenge["slots"]}
                    if challenge else set(daily._planned_questions(connection,catalog,instant.date())))
    return [q for q in catalog["questions"] if q["id"] not in excluded]


def prompts(db, catalog, *, now=None):
    available = _available(db, catalog, now)
    by_id = {q["id"]: q for q in available}
    ids = daily.balanced_questions(available, SystemRandom().randrange(1 << 30))
    return [{"question_id":q["id"], "prompt":q["prompt"], "category":daily.question_category(q),
             "accepted_scope":q.get("accepted_scope",""), "ranked":False}
            for q in (by_id[qid] for qid in ids)]


def check(db, catalog, question_id, answer, *, now=None):
    questions = _available(db, catalog, now)
    if question_id not in {q["id"] for q in questions}:
        raise ValueError("Practice prompt is unavailable")
    return AnswerMatcher({"questions":questions}).validate(question_id,answer)


def check_scored(db, catalog, question_id, answer, *, now=None):
    """Read only: valid practice answers use measured counts or starter points."""
    match=check(db,catalog,question_id,answer,now=now)
    if match["status"]!="accepted":
        return {"match":match}
    stats=rarity.stats(db,catalog,question_id)
    measured=rarity.score(stats["counts"][match["answer"]["id"]],stats["sample_size"],locale="en")
    question=rarity._question(catalog,question_id)
    editorial=estimates.receipt(estimates.for_question(question),match["answer"]["id"])
    estimate=editorial if measured["points"] is None else None
    calibrated=estimates.calibrated_receipt(measured,editorial)
    return {"match":match,"rarity":measured,"estimated_rarity":estimate,
            "game_rarity":calibrated,**daily.game_reward("accepted",measured,estimate,calibrated)}

def report(db, reviews_db, catalog, question_id, answer, *, source="", note="", now=None):
    """Only review unresolved non-daily prompts; never grant points or votes."""
    from . import reviews
    match=check(db,catalog,question_id,answer,now=now)
    if match["status"] not in {"not_found","confirm","ambiguous"}:
        raise ValueError("Only unresolved, valid answers can be reported")
    return reviews.submit(reviews_db,catalog,question_id,answer,source=source,note=note)
