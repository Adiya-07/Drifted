"""Read-only practice against live catalog prompts excluded from today's daily.

Practice never creates a rarity snapshot, daily round, streak, or observation.
Its local timer and correctness count are intentionally not competitive scores.
"""
from random import SystemRandom

from . import daily
from .match import AnswerMatcher


def _available(db, catalog, now):
    instant = daily._clock(now)
    with daily._connect(db) as connection:
        challenge = daily._load_challenge(connection, instant.date())
        excluded = ({slot["question_id"] for slot in challenge["slots"]}
                    if challenge else set(daily.default_questions(catalog, instant.date())))
    return [q for q in catalog["questions"] if q["id"] not in excluded]


def prompts(db, catalog, *, now=None):
    available = _available(db, catalog, now)
    SystemRandom().shuffle(available)
    return [{"question_id":q["id"], "prompt":q["prompt"], "category":q["category"],
             "accepted_scope":q.get("accepted_scope",""), "ranked":False}
            for q in available[:daily.DEFAULT_QUESTIONS]]


def check(db, catalog, question_id, answer, *, now=None):
    questions = _available(db, catalog, now)
    if question_id not in {q["id"] for q in questions}:
        raise ValueError("Practice prompt is unavailable")
    return AnswerMatcher({"questions":questions}).validate(question_id,answer)
