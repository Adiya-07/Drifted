"""Private operator diagnostics from existing data; never a player API."""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
from pathlib import Path
import sqlite3
import unicodedata

from . import daily, estimates, rarity
from .catalog import question_fingerprint
from .match import AnswerMatcher


@contextmanager
def _readonly(path):
    """Missing stores are not created; present ones are queried in a read transaction."""
    path = Path(path)
    if not path.exists():
        yield None
        return
    connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=15)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA query_only=ON")
        connection.execute("BEGIN")
        yield connection
    finally:
        connection.close()


def _tables(connection):
    return {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _scope(catalog):
    return {q["id"]: (question_fingerprint(catalog, q), q) for q in catalog["questions"]}


def _current(scope, qid, fingerprint):
    return qid in scope and scope[qid][0] == fingerprint


# Unicode blocks indicate script coverage, not the language or correctness
# of a translation. Counting distinct answer entities avoids alias inflation.
SCRIPT_BLOCKS = {"ta": (0x0B80, 0x0BFF), "te": (0x0C00, 0x0C7F),
                 "kn": (0x0C80, 0x0CFF), "ml": (0x0D00, 0x0D7F)}


def _script_coverage(matcher, qid):
    entities = {locale: set() for locale in SCRIPT_BLOCKS}
    for key, matches in matcher.index[qid].items():
        if len(matches) != 1:
            continue
        aid = next(iter(matches))
        for locale, (start, end) in SCRIPT_BLOCKS.items():
            if any(start <= ord(ch) <= end and unicodedata.category(ch).startswith("L")
                   for ch in key):
                entities[locale].add(aid)
    return {locale: len(ids) for locale, ids in entities.items()}


def _rewards(question, counts):
    total = sum(counts.values())
    stage = ("editorial" if total < rarity.MIN_SAMPLE else
             "blending" if total < estimates.FULL_MEASURED_SAMPLE else "measured")
    tiers = estimates.for_question(question)
    available = Counter()
    bases = Counter()
    ceiling = 0
    for aid, count in counts.items():
        measured = rarity.score(count, total, locale="en")
        editorial = estimates.receipt(tiers, aid)
        blend = estimates.calibrated_receipt(measured, editorial)
        reward = daily.game_reward("accepted", measured, editorial, blend)
        basis = reward["points_basis"]
        tier = {"blended": blend, "rarity": measured, "estimate": editorial}.get(basis)
        available[tier["tier_id"] if tier else "starter"] += 1
        bases[basis] += 1
        ceiling = max(ceiling, reward["game_points"])
    return {
        "observations": total,
        "distinct_answers_observed": sum(n > 0 for n in counts.values()),
        "calibration_stage": stage,
        "observations_until_measured": max(0, estimates.FULL_MEASURED_SAMPLE - total),
        "editorial_answers": len(tiers),
        "available_game_tiers": dict(available),
        "available_reward_bases": dict(bases),
        "maximum_game_points": ceiling,
    }


def _vote_counts(connection, scope):
    counts = {qid: {a["id"]: 0 for a in q["answers"]} for qid, (_, q) in scope.items()}
    historical = 0
    if connection is not None:
        for row in connection.execute("""SELECT question_id, fingerprint, answer_id, COUNT(*) AS n
                FROM rarity_votes GROUP BY question_id, fingerprint, answer_id"""):
            qid, stamp, aid, n = row
            if _current(scope, qid, stamp):
                if aid not in counts[qid]:
                    raise ValueError("Stored vote is outside its current question snapshot")
                counts[qid][aid] = n
            else:
                historical += n
    return counts, historical


def _review_counts(connection, scope):
    current = {qid: Counter() for qid in scope}
    historical = Counter()
    if connection is not None:
        for qid, stamp, state, status, n, occurrences in connection.execute("""
                SELECT question_id, fingerprint, state, match_status, COUNT(*), SUM(occurrences)
                FROM reports GROUP BY question_id, fingerprint, state, match_status"""):
            if state not in {"pending", "approved_alias", "approved_missing", "rejected"}:
                raise ValueError("Unknown correction report state")
            if status not in {"not_found", "confirm", "ambiguous"}:
                raise ValueError("Unknown correction match status")
            bucket = current[qid] if _current(scope, qid, stamp) else historical
            bucket["reports"] += n
            bucket["occurrences"] += occurrences
            bucket[state] += n
            if state == "pending":
                bucket["pending_occurrences"] += occurrences
                bucket["pending_" + status] += n
    return current, historical


def _empty_play():
    return Counter(opened=0, accepted=0, skipped=0, timed_out=0, unresolved=0)


def _daily_counts(connection, scope):
    """Only v4 has explicit question-open events; exclude never-opened timeouts.

    An unresolved window is not necessarily an abandoned question (it may be
    active or elapsed without a persisted timeout). Never call expiry here.
    """
    per_question = {qid: _empty_play() for qid in scope}
    historical = _empty_play()
    rounds = Counter(started=0, completed=0, older_policy_started=0)
    if connection is None:
        return per_question, historical, rounds
    tables = _tables(connection)
    required = {"daily_challenges", "daily_rounds", "daily_windows", "daily_picks"}
    if not required.intersection(tables):
        return per_question, historical, rounds
    if not required <= tables:
        raise ValueError("Incomplete daily database schema")
    # Do not select participant IDs, raw answers, notes, or receipt bodies.
    for day_value, n, completed in connection.execute("""
            SELECT day, COUNT(*), COUNT(completed_at)
            FROM daily_rounds GROUP BY day ORDER BY day"""):
        day = daily._parse_day(day_value)
        challenge = daily._load_challenge(connection, day)
        if challenge is None:
            raise ValueError("Round has no frozen challenge")
        if challenge["policy"] != daily.DAILY_POLICY:
            rounds["older_policy_started"] += n
            continue
        rounds["started"] += n
        rounds["completed"] += completed
        # Only explicit opens count as exposure; midnight can create timeout
        # receipts for positions that a player never reached.
        for position, outcome, status, count in connection.execute("""
                SELECT w.position, p.outcome, json_extract(p.receipt, '$.status'), COUNT(*)
                FROM daily_windows AS w
                LEFT JOIN daily_picks AS p ON p.day=w.day
                    AND p.participant_key=w.participant_key AND p.position=w.position
                WHERE w.day=?
                GROUP BY w.position, p.outcome, json_extract(p.receipt, '$.status')
                """, (day_value,)):
            if not 1 <= position <= len(challenge["slots"]):
                raise ValueError("Question window outside frozen challenge")
            _, payload, question = daily._slot(connection, challenge, position)
            qid = question["id"]
            bucket = (per_question[qid] if _current(scope, qid, payload["fingerprint"])
                      else historical)
            if outcome is None:
                result = "unresolved"
            elif outcome == "accepted" and status == "accepted":
                result = "accepted"
            elif outcome == "passed" and status in {"passed", "timed_out"}:
                result = "timed_out" if status == "timed_out" else "skipped"
            else:
                raise ValueError("Unexpected stored pick outcome")
            bucket["opened"] += count
            bucket[result] += count
    return per_question, historical, rounds


def _play_summary(counter):
    resolved = counter["accepted"] + counter["skipped"] + counter["timed_out"]
    return {**counter, "resolved": resolved,
            "acceptance_among_resolved": (round(counter["accepted"] / resolved, 4)
                                          if resolved else None)}


def audit(catalog, rarity_db, reviews_db):
    """Inspect exact-snapshot aggregate data from a local trusted pilot.

    Read views are independently consistent, not a cross-database transaction.
    Never report identities, answers, notes, evidence links or exact counts per answer.
    """
    scope = _scope(catalog)
    with _readonly(rarity_db) as connection:
        has_rarity = connection is not None
        counts, historical_votes = _vote_counts(connection, scope)
        plays, historical_plays, rounds = _daily_counts(connection, scope)
    with _readonly(reviews_db) as connection:
        has_reviews = connection is not None
        report_counts, historical_reports = _review_counts(connection, scope)
    matcher = AnswerMatcher(catalog)
    questions = []
    for qid, (_, question) in scope.items():
        questions.append({
            "question_id": qid, "version": question["version"], "prompt": question["prompt"],
            "focus": daily.rotation_focus(question), "category": daily.question_category(question),
            "ordinary": bool(daily.round_pool(question)) and not daily.specialist_question(question),
            "canonical_answers": len(question["answers"]),
            "native_script_answer_coverage": _script_coverage(matcher, qid),
            "rarity": _rewards(question, counts[qid]),
            "daily": _play_summary(plays[qid]),
            "reviews": {**report_counts[qid], "pending": report_counts[qid]["pending"],
                        "pending_occurrences": report_counts[qid]["pending_occurrences"]},
        })
    # Surface prompts with outstanding reports first. Low-sample rate is descriptive only.
    questions.sort(key=lambda q: (-q["reviews"]["pending_occurrences"], q["question_id"]))
    totals = _empty_play()
    total_reports = Counter()
    for qid in scope:
        totals.update(plays[qid])
        total_reports.update(report_counts[qid])
    ordinary = [q for q in questions if q["ordinary"]]
    return {
        "policy": "operator-playtest-audit-v1",
        "stores": {"rarity_present": has_rarity, "reviews_present": has_reviews},
        "summary": {
            "ordinary_questions": len(ordinary),
            "ordinary_calibration_stages": dict(Counter(q["rarity"]["calibration_stage"] for q in ordinary)),
            "ordinary_canonical_answers": sum(q["canonical_answers"] for q in ordinary),
            "ordinary_native_script_answer_coverage": {locale: sum(q["native_script_answer_coverage"][locale]
                                                               for q in ordinary) for locale in SCRIPT_BLOCKS},
            "ordinary_without_observations": sum(q["rarity"]["observations"] == 0 for q in ordinary),
            "ordinary_without_trench_option": sum("kodi" not in q["rarity"]["available_game_tiers"] for q in ordinary),
            "current_accepted_observations": sum(sum(v.values()) for v in counts.values()),
            "historical_accepted_observations": historical_votes,
            "daily_v4_rounds": dict(rounds),
            "current_daily_windows": _play_summary(totals),
            "historical_daily_windows": _play_summary(historical_plays),
            "current_reports": {**total_reports, "pending": total_reports["pending"]},
            "historical_reports": {**historical_reports, "pending": historical_reports["pending"]},
        },
        "questions": questions,
        "limitations": [
            "Private operator report only; do not publish even aggregate small-cohort data.",
            "Observations are accepted first votes per participant and question snapshot, not unique people.",
            "Acceptance among resolved opened v4 windows measures gameplay completion, not matcher accuracy.",
            "Script coverage counts canonical answer entries with at least one unambiguous strict-match name/alias in that Unicode script; not translation accuracy or native-speaker verification.",
            "Practice outcomes and unreported failed attempts are not measured. Reports are voluntary; repeats are occurrences, not distinct players.",
            "Active or unfinalized elapsed windows remain unresolved. Older policies and never-opened midnight timeouts are excluded from question rates.",
            "Current reward availability uses live counts and is not a claim about a frozen daily or true answer probabilities.",
            "Synthetic/demo stores are indistinguishable from real cohorts here; keep them separate. Missing stores mean no data available.",
        ],
    }
