"""Daily, resumable Drifted rounds using the trusted local rarity database."""
from __future__ import annotations

import json
import math
import random
import sqlite3
from contextlib import contextmanager
from functools import lru_cache
from datetime import date, datetime, time, timedelta, timezone

from . import rarity, estimates, season
from .match import AnswerMatcher

IST = timezone(timedelta(hours=5,minutes=30),"IST")
TIMEZONE_NAME = "Asia/Kolkata"
LEGACY_POLICY = "daily-v1"
ROUND_POLICY = "daily-v2"
QUESTION_POLICY = "daily-v3"
DAILY_POLICY = "daily-v4"
STARTER_POINTS = 10
ROUND_DURATION = 300
QUESTION_DURATION = 25
DEFAULT_QUESTIONS = 7
ROTATION_COOLDOWN_DAYS = 7
MAX_QUESTIONS = 10
SCHEMA = """
CREATE TABLE IF NOT EXISTS daily_challenges (
    day TEXT PRIMARY KEY,
    digest TEXT NOT NULL UNIQUE,
    payload TEXT NOT NULL,
    published_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS daily_rounds (
    day TEXT NOT NULL REFERENCES daily_challenges(day),
    participant_key TEXT NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    PRIMARY KEY(day,participant_key)
);
CREATE INDEX IF NOT EXISTS daily_rounds_participant_day ON daily_rounds(participant_key,day);
CREATE TABLE IF NOT EXISTS daily_windows (
    day TEXT NOT NULL,
    participant_key TEXT NOT NULL,
    position INTEGER NOT NULL CHECK(position>=1),
    opened_at TEXT NOT NULL,
    PRIMARY KEY(day,participant_key,position),
    FOREIGN KEY(day,participant_key) REFERENCES daily_rounds(day,participant_key)
);
CREATE TABLE IF NOT EXISTS daily_picks (
    day TEXT NOT NULL,
    participant_key TEXT NOT NULL,
    position INTEGER NOT NULL CHECK(position>=1),
    outcome TEXT NOT NULL CHECK(outcome IN ('accepted','passed')),
    receipt TEXT NOT NULL,
    resolved_at TEXT NOT NULL,
    PRIMARY KEY(day,participant_key,position),
    FOREIGN KEY(day,participant_key) REFERENCES daily_rounds(day,participant_key)
);
"""
GLYPHS = {"common":"⬜","familiar":"🟩","rare":"🟦","deep_cut":"🟪","kodi":"🟨",
          "unranked":"☕","passed":"⬛","timed_out":"⌛"}

@contextmanager
def _connect(db):
    with rarity._connect(db) as connection:
        connection.executescript(SCHEMA)
        yield connection

def _clock(now=None):
    instant = datetime.now(timezone.utc) if now is None else now
    if not isinstance(instant,datetime) or instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("Supply a timezone-aware instant")
    return instant.astimezone(IST)

def _parse_day(value):
    if isinstance(value,date) and not isinstance(value,datetime):
        return value
    if not isinstance(value,str):
        raise ValueError("Use a date in YYYY-MM-DD format")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("Use a date in YYYY-MM-DD format") from exc
    if parsed.isoformat()!=value:
        raise ValueError("Use a date in YYYY-MM-DD format")
    return parsed

def _stamp(instant):
    return instant.astimezone(timezone.utc).isoformat(timespec="microseconds")

def _window(day):
    return {"starts_at":datetime.combine(day,time.min,IST).isoformat(),
            "ends_at":datetime.combine(day+timedelta(days=1),time.min,IST).isoformat(),
            "timezone":TIMEZONE_NAME}

def question_category(question):
    """Old composer filmographies belong to music without altering frozen data."""
    kinds = question.get("filmography", {}).get("credit_kinds", ())
    if any(kind in {"composer", "score_composer", "song_composer"} for kind in kinds):
        return "music"
    return question["category"]


def specialist_question(question):
    return bool(question.get("filmography") or question.get("specialist"))


# Keep question fingerprints intact. Only broad legacy prompts belong to
# ordinary rotation; smaller or specialist pools remain available for themed play.
CASUAL_LEGACY = {
    "geo-indian-states": "geography",
    "geo-south-hill-stations": "geography",
    "food-south-breakfast": "regional",
    "food-kerala-sadya": "regional",
    "lifestyle-south-indian-restaurants": "regional",
}


def round_pool(question):
    return question.get("round_pool", CASUAL_LEGACY.get(question["id"]))


# These selection-only labels are deliberately outside older frozen questions.
SOUTH_FOCUS = {"p4-south-districts", "p4-dosa-types", "geo-south-hill-stations",
               "food-south-breakfast", "food-kerala-sadya", "lifestyle-south-indian-restaurants"}
INDIA_FOCUS = {"geo-indian-states", "p4-state-capitals", "p4-indian-rivers",
                "p4-breakfast-india", "p4-indian-garments", "p4-indian-languages",
                "p4-indian-dances", "casual-indian-festivals", "casual-indian-snacks",
                "casual-indian-sweets"}
WORLD_FOCUS = {"casual-asia", "casual-europe", "p4-africa", "p4-north-america"}
INTERNATIONAL_PERIOD = 4

def rotation_focus(question):
    qid = question["id"]
    return question.get("rotation_focus") or (
        "south" if qid in SOUTH_FOCUS else "india" if qid in INDIA_FOCUS
        else "international" if qid in WORLD_FOCUS else "general")

# Avoid asking nearly identical questions in the same dive.
TOPIC_FAMILIES = (
    {"p41-south-cities", "p41-india-cities", "p4-south-districts", "p4-state-capitals", "p42-south-airports"},
    {"p41-south-rivers", "p4-indian-rivers"},
    {"geo-south-hill-stations", "p5-india-hill-stations"},
    {"p41-south-festivals", "casual-indian-festivals"},
    {"p41-south-dances", "p4-indian-dances"},
    {"p41-south-sweets", "casual-indian-sweets", "p42-south-payasam"},
    {"p41-south-snacks", "casual-indian-snacks"},
    {"food-south-breakfast", "p4-breakfast-india", "p4-dosa-types", "p42-south-idli"},
    {"p41-south-rice", "p4-rice-dishes", "p42-biryani"},
    {"p41-south-chutneys", "p4-sauces", "p42-south-pickles"},
    {"p41-south-sarees", "p4-indian-garments", "p42-south-crafts", "casual-clothing", "p5-trousers-shorts", "p7-fabrics"},
    {"p41-south-actors", "p41-south-actresses"},
    {"p41-south-games", "p4-board-games", "p4-card-games", "p6-toys"},
    {"casual-kitchen", "p4-cleaning", "p6-household-appliances"},
    {"p4-bags", "p6-containers"},
    {"p4-dairy", "p6-cheeses"},
    {"casual-sports", "p6-sports-equipment"},
    {"p41-india-cricketers", "p42-t20-teams", "p42-ipl-teams"},
    {"p41-india-monuments", "p42-south-forts"},
    {"casual-instruments", "p42-south-instruments"},
    {"lifestyle-chennai-malls", "p42-south-malls"},
    {"p7-south-crops", "casual-fruits", "casual-vegetables", "p4-pulses", "casual-spices-herbs", "p4-trees"},
    {"p7-paper", "casual-stationery-items"},
    {"p7-rooms", "p4-furniture"},
)
FAMILY = {qid:i for i,group in enumerate(TOPIC_FAMILIES) for qid in group}
# Editorial accessibility—not player-measured difficulty. Prefer at most one
# prompt requiring specialist cultural/geographic familiarity.
CHALLENGING = {"p41-south-sarees", "p41-south-directors", "p41-south-dances",
               "p42-south-crafts", "p41-india-parks", "p41-india-monuments",
               "p42-south-forts"}

def _regional_plan(pool, seed, last_seen):
    """Prefer four South Indian prompts, one India-wide and two broad prompts.

    International replaces one broad slot every fourth day. Fall back to the
    Phase 4.1 mix for smaller catalogs or constrained history before relaxing
    the cooldown. Published historical challenges retain their frozen prompts.
    """
    global_slot = seed % INTERNATIONAL_PERIOD == 0
    strong = ["india", "south", "south", "south", "south", "general",
              "international" if global_slot else "general"]
    legacy = ["international" if global_slot else "india", "south", "south",
              "south", "india", "general", "general"]
    def choose(slots, strict, easy):
        grouped = {focus: [q for q in pool if round_pool(q) and not specialist_question(q)
                           and rotation_focus(q) == focus] for focus in set(slots)}
        if any(len(grouped[focus]) < slots.count(focus) for focus in grouped):
            return None
        chosen=[]; categories={}; families=set()
        def fill(i):
            if i==len(slots):
                return True
            for q in grouped[slots[i]]:
                qid=q["id"]; cat=question_category(q); family=FAMILY.get(qid)
                if q in chosen or categories.get(cat,0)>=2 or family is not None and family in families:
                    continue
                if easy and qid in CHALLENGING and any(x["id"] in CHALLENGING for x in chosen):
                    continue
                if strict and last_seen and last_seen.get(qid,0)>=seed-ROTATION_COOLDOWN_DAYS:
                    continue
                chosen.append(q); categories[cat]=categories.get(cat,0)+1
                if family is not None: families.add(family)
                if fill(i+1): return True
                chosen.pop(); categories[cat]-=1
                if family is not None: families.remove(family)
            return False
        return chosen if fill(0) else None
    for strict in (True, False):
        for slots, order in ((strong, (5,1,0,2,6,3,4)), (legacy, (5,1,0,2,6,4,3))):
            for easy in (True, False):
                result=choose(slots, strict, easy)
                if result:
                    return [result[i]["id"] for i in order]
    return None

def balanced_questions(questions, seed, *, last_seen=None):
    """Seven quick, open-response prompts; difficulty comes from rarity.

    Standard catalog: South Indian first, pan-Indian second, with general
    and periodic international prompts. Detailed filmographies, dates, awards
    and local directories are available for custom curation, not default rounds.
    Daily and practice use the same planner; only their seeds/exclusions differ.
    """
    pool = sorted(questions, key=lambda q: q["id"])
    random.Random(seed).shuffle(pool)
    # Stable sort after shuffling gives unused/least-recently-used prompts
    # first, with a date-seeded tie breaker. Practice does not supply history.
    if last_seen:
        pool.sort(key=lambda q: last_seen.get(q['id'], 0))
    regional = _regional_plan(pool, seed, last_seen)
    if regional is not None:
        return regional
    selected = []

    def pick(group=None, *, categories=None, limit=True):
        for q in pool:
            if q in selected or specialist_question(q):
                continue
            if group is not None and round_pool(q) != group:
                continue
            category = question_category(q)
            if categories is not None and category not in categories:
                continue
            if limit and sum(question_category(x) == category for x in selected) >= 2:
                continue
            selected.append(q)
            return q
        return None

    # Reserve the regional slot first to prevent three food questions.
    regional = pick("regional")
    geography = pick("geography")
    entertainment = pick("entertainment")
    everyday = [
        pick("everyday", categories={"food"}),
        pick("everyday", categories={"lifestyle"}),
        pick("everyday", categories={"nature", "sports"}),
        pick("everyday"),
    ]
    # Small or third-party catalogs may lack these pools; maintain useful
    # fallback behavior without promoting multiple specialist questions.
    while len(selected) < min(DEFAULT_QUESTIONS, len(pool)):
        if not (pick("everyday") or pick(limit=False)):
            break
    if len(selected) < min(DEFAULT_QUESTIONS, len(pool)):
        special = next((q for q in pool if specialist_question(q) and q not in selected), None)
        if special is not None:
            selected.append(special)
    ordered = [everyday[0], geography, everyday[1], entertainment,
               everyday[2], regional, everyday[3]]
    ordered = [q for q in ordered if q is not None]
    ordered.extend(q for q in selected if q not in ordered)
    return [q["id"] for q in ordered]


# Preserve the old reference calendar through December 29 (IST).
COMMON_DAILY_START = date(2026, 12, 30)


def common_questions(questions, seed, *, last_seen=None):
    """Globally accessible, non-specialist prompts only; no regional fallback."""
    pool = sorted((q for q in questions if round_pool(q)
                   and not specialist_question(q)
                   and rotation_focus(q) in {"general", "international"}), key=lambda q: q["id"])
    random.Random(seed).shuffle(pool)
    last_seen = last_seen or {}
    pool.sort(key=lambda q: last_seen.get(q["id"], 0))
    result = []
    categories = {}
    families = set()
    # Prefer a fresh and distinct category, then two per category.
    # Relax cooldown only if the bank cannot fill a seven-question round.
    for fresh, cap, distinct_family in ((True,1,True),(True,2,True),
                                        (True,7,True),(True,7,False),
                                        (False,2,True),(False,7,False)):
        for q in pool:
            qid, cat = q["id"], question_category(q)
            family = FAMILY.get(qid)
            if qid in result or categories.get(cat,0) >= cap:
                continue
            if fresh and last_seen.get(qid,0) >= seed-ROTATION_COOLDOWN_DAYS:
                continue
            if distinct_family and family is not None and family in families:
                continue
            result.append(qid)
            categories[cat] = categories.get(cat,0)+1
            if family is not None:
                families.add(family)
            if len(result) == DEFAULT_QUESTIONS:
                return result
    return result


def _plan_for_day(questions, day, *, last_seen=None):
    planner = common_questions if day >= COMMON_DAILY_START else balanced_questions
    return planner([q for q in questions if not q.get("review_only")], day.toordinal(), last_seen=last_seen)


def _rotation_signature(catalog):
    """The rotation depends only on selection metadata, never on answer text."""
    return tuple(sorted((q["id"], question_category(q), round_pool(q) or "",
                         specialist_question(q), rotation_focus(q)) for q in catalog["questions"] if not q.get("review_only")))


@lru_cache(maxsize=24)
def _rotation_year(signature, year):
    # Plans replay deterministically within five-year eras, making a fresh
    # installation predictable without a database or an unbounded date loop.
    # Real published history always takes precedence at era boundaries.
    anchor = year - ((year - 2026) % 5)
    if year > max(1, anchor):
        previous = _rotation_year(signature, year-1)
        recent = previous[-ROTATION_COOLDOWN_DAYS:]
        start = date(year, 1, 1).toordinal()
        last_seen = {qid: start-len(recent)+i
                     for i, ids in enumerate(recent) for qid in ids}
    else:
        last_seen = {}
    pool = [{"id":qid,"category":category,"round_pool":group or None,
             "specialist":special,"rotation_focus":focus} for qid,category,group,special,focus in signature]
    day = date(year,1,1)
    plans = []
    while day.year == year:
        seed = day.toordinal()
        ids = tuple(_plan_for_day(pool,day,last_seen=last_seen))
        plans.append(ids)
        last_seen.update({qid:seed for qid in ids})
        if day == date.max:
            break
        day += timedelta(days=1)
    return tuple(plans)


def _reference_plan(signature, day):
    return _rotation_year(signature,day.year)[(day-date(day.year,1,1)).days]


def default_questions(catalog, day, *, recent=None):
    """Deterministic rotation; actual published rounds override planned history.

    recent maps earlier dates to question IDs. A seven-day cooldown is a
    preference, not a reason to violate category balance or shorten a dive.
    """
    day = _parse_day(day)
    sig = _rotation_signature(catalog)
    planned = _reference_plan(sig,day)
    if recent:
        last_seen = {}
        for lag in range(ROTATION_COOLDOWN_DAYS,0,-1):
            if day.toordinal() <= lag:
                continue
            prior = day-timedelta(days=lag)
            ids = recent.get(prior)
            if ids is None:
                ids = _reference_plan(sig,prior)
            last_seen.update({qid:prior.toordinal() for qid in ids})
        # If the reference plan already respects actual history, leave its
        # stable order intact. Otherwise choose least recently seen prompts.
        if any(qid in last_seen for qid in planned):
            planned = _plan_for_day(catalog["questions"],day,last_seen=last_seen)
    if not planned:
        raise ValueError("No questions available")
    return season.order(day, planned)


def _planned_questions(connection,catalog,day):
    day = _parse_day(day)
    recent = {}
    for lag in range(ROTATION_COOLDOWN_DAYS,0,-1):
        if day.toordinal() <= lag:
            continue
        prior = day-timedelta(days=lag)
        challenge = _load_challenge(connection,prior)
        if challenge:
            recent[prior] = [slot["question_id"] for slot in challenge["slots"]]
    return default_questions(catalog,day,recent=recent)


def planned_questions(db,catalog,day):
    """Read-only preview using the same history as atomic daily publication."""
    with _connect(db) as connection:
        published = _load_challenge(connection,_parse_day(day))
        if published:
            return [slot["question_id"] for slot in published["slots"]]
        return _planned_questions(connection,catalog,day)


def _load_challenge(connection,day):
    row = connection.execute("SELECT * FROM daily_challenges WHERE day=?",(day.isoformat(),)).fetchone()
    if row is None:
        return None
    if rarity._digest(row["payload"])!=row["digest"]:
        raise ValueError("Daily challenge integrity check failed")
    payload=json.loads(row["payload"])
    if payload["day"]!=day.isoformat() or payload["policy"] not in {LEGACY_POLICY,ROUND_POLICY,QUESTION_POLICY,DAILY_POLICY} or payload["timezone"]!=TIMEZONE_NAME:
        raise ValueError("Unsupported daily challenge")
    legacy=payload["policy"]==LEGACY_POLICY
    if payload["policy"]==ROUND_POLICY and (type(payload.get("duration_seconds")) is not int or payload["duration_seconds"]!=ROUND_DURATION):
        raise ValueError("Unsupported daily round duration")
    if payload["policy"] in {QUESTION_POLICY,DAILY_POLICY} and (type(payload.get("question_duration_seconds")) is not int or payload["question_duration_seconds"]!=QUESTION_DURATION):
        raise ValueError("Unsupported daily question duration")
    slots=payload["slots"]
    if not 1<=len(slots)<=(5 if legacy else MAX_QUESTIONS) or len({s["question_id"] for s in slots})!=len(slots):
        raise ValueError("Invalid daily challenge slots")
    return {**payload,"challenge_id":row["digest"],"published_at":row["published_at"]}

def _publish(connection,catalog,day,question_ids,instant,policy=DAILY_POLICY):
    if policy not in {QUESTION_POLICY,DAILY_POLICY}:
        raise ValueError("Unsupported daily challenge")
    existing = _load_challenge(connection,day)
    if existing is not None:
        if question_ids is not None and list(question_ids)!=[s["question_id"] for s in existing["slots"]]:
            raise ValueError("Daily challenge is already frozen")
        return existing
    qids=_planned_questions(connection,catalog,day) if question_ids is None else list(question_ids)
    if not 1<=len(qids)<=MAX_QUESTIONS or not all(isinstance(q,str) for q in qids) or len(set(qids))!=len(qids):
        raise ValueError("Choose 1–10 distinct question IDs")
    slots=[]
    for qid in qids:
        question=rarity._question(catalog,qid)
        if question.get("review_only"):
            raise ValueError("Review-only questions cannot be published")
        snap=rarity._freeze(connection,catalog,qid)
        slots.append({"question_id":qid,"question_version":snap["question_version"],
                      "snapshot_id":snap["snapshot_id"],"ranked":snap["ranked"],
                      "prompt":question["prompt"],"category":question_category(question)})
        if policy == DAILY_POLICY and (gem := season.gem(day, question)):
            slots[-1]["gem"] = gem
        if policy==DAILY_POLICY and snap["sample_size"]<estimates.FULL_MEASURED_SAMPLE:
            tiers=estimates.for_question(question)
            if tiers:
                slots[-1]["recognition_estimates"]={aid:estimates.receipt(tiers,aid) for aid in tiers}
                slots[-1]["reward_policy"]=estimates.CALIBRATION_POLICY
    payload={"day":day.isoformat(),"policy":policy,"timezone":TIMEZONE_NAME,
             "question_duration_seconds":QUESTION_DURATION,"slots":slots}
    encoded=rarity._json(payload)
    digest=rarity._digest(encoded)
    connection.execute("INSERT INTO daily_challenges(day,digest,payload,published_at) VALUES(?,?,?,?)",
                       (day.isoformat(),digest,encoded,_stamp(instant)))
    return {**payload,"challenge_id":digest,"published_at":_stamp(instant)}

def _public(challenge,day):
    return {"date":day.isoformat(),"challenge_id":challenge["challenge_id"],**_window(day),
            "question_count":len(challenge["slots"]),"ranked_questions":sum(s["ranked"] for s in challenge["slots"]),
            "timer_mode":{LEGACY_POLICY:"untimed",ROUND_POLICY:"round",QUESTION_POLICY:"question",DAILY_POLICY:"question"}[challenge["policy"]],
            "duration_seconds":challenge.get("duration_seconds"),
            "question_duration_seconds":challenge.get("question_duration_seconds"),
            "published_at":challenge["published_at"],"reveal_mode":challenge["policy"]==DAILY_POLICY}

def publish(db,catalog,day=None,question_ids=None,*,now=None,policy=DAILY_POLICY):
    """Operator: freeze today or a future date; never overwrite/backdate."""
    instant=_clock(now)
    day=instant.date() if day is None else _parse_day(day)
    if day==date.max:
        raise ValueError("Date is outside supported challenge range")
    if day<instant.date():
        raise ValueError("Cannot publish a past daily challenge")
    if question_ids is not None and not isinstance(question_ids,(list,tuple)):
        raise ValueError("Choose question IDs as a list")
    with _connect(db) as connection:
        connection.execute("BEGIN IMMEDIATE")
        challenge=_publish(connection,catalog,day,question_ids,instant,policy)
    return _public(challenge,day)

def today(db,*,now=None):
    day=_clock(now).date()
    with _connect(db) as connection:
        challenge=_load_challenge(connection,day)
    if challenge is None:
        return {"date":day.isoformat(),"status":"not_published",**_window(day)}
    return {**_public(challenge,day),"status":"published"}

def _round(connection,day,key):
    return connection.execute("SELECT * FROM daily_rounds WHERE day=? AND participant_key=?",
                              (day.isoformat(),key)).fetchone()

def _picks(connection,day,key):
    return connection.execute("SELECT * FROM daily_picks WHERE day=? AND participant_key=? ORDER BY position",
                              (day.isoformat(),key)).fetchall()

def _slot(connection,challenge,position):
    slot=challenge["slots"][position-1]
    payload,q=rarity._load(connection,slot["snapshot_id"])
    if q["id"]!=slot["question_id"] or q["version"]!=slot["question_version"]:
        raise ValueError("Daily slot snapshot mismatch")
    if (sum(payload["counts"].values())>=rarity.MIN_SAMPLE)!=slot["ranked"]:
        raise ValueError("Daily slot ranking mismatch")
    return slot,payload,q

def _active_question(connection,challenge,position):
    slot,payload,q=_slot(connection,challenge,position)
    return {"position":position,"question_id":q["id"],"question_version":q["version"],
            "prompt":q["prompt"],"category":slot["category"],"accepted_scope":q.get("accepted_scope",""),"ranked":slot["ranked"]}

def _localized_receipt(receipt,locale):
    # Do not expose snapshot IDs or the full frozen catalog to game clients.
    receipt={k:v for k,v in receipt.items() if k!="snapshot_id"}
    if "rarity" in receipt:
        receipt["rarity"]=rarity._with_label(receipt["rarity"],locale)
    return receipt

def _deadline(connection,challenge,day,round_row,picks):
    """The next window starts at the previous resolution, not at a client refresh."""
    policy=challenge["policy"]
    if policy==LEGACY_POLICY:
        return None
    midnight=datetime.combine(day+timedelta(days=1),time.min,IST)
    start=datetime.fromisoformat(round_row["started_at"])
    if policy==ROUND_POLICY:
        return min(start+timedelta(seconds=challenge["duration_seconds"]),midnight)
    if len(picks)==len(challenge["slots"]):
        return None
    if policy==DAILY_POLICY:
        window=connection.execute("SELECT opened_at FROM daily_windows WHERE day=? AND participant_key=? AND position=?",
            (day.isoformat(),round_row["participant_key"],len(picks)+1)).fetchone()
        if window is None:
            return None
        start=datetime.fromisoformat(window["opened_at"])
    elif picks:
        start=datetime.fromisoformat(picks[-1]["resolved_at"])
    return min(start+timedelta(seconds=challenge["question_duration_seconds"]),midnight)


def _expire(connection,challenge,day,key,instant):
    """Resolve elapsed windows at their deadlines, without adding rarity votes."""
    row=_round(connection,day,key)
    if row is None or row["completed_at"] is not None:
        return
    picks=_picks(connection,day,key)
    deadline=_deadline(connection,challenge,day,row,picks)
    if challenge["policy"]==DAILY_POLICY:
        midnight=datetime.combine(day+timedelta(days=1),time.min,IST)
        n=len(challenge["slots"])
        if instant<midnight and (deadline is None or instant<deadline):
            return
        # A timeout resolves only the currently opened prompt. At midnight
        # all unreached prompts expire, including a player waiting at a reveal.
        end=n if instant>=midnight else len(picks)+1
        last_at=midnight
        for pos in range(len(picks)+1,end+1):
            slot=challenge["slots"][pos-1]
            last_at=deadline if pos==len(picks)+1 and deadline is not None else midnight
            receipt={"status":"timed_out","question_id":slot["question_id"],
                     "question_version":slot["question_version"],"points":0 if slot["ranked"] else None}
            connection.execute("INSERT INTO daily_picks(day,participant_key,position,outcome,receipt,resolved_at) VALUES(?,?,?,?,?,?)",
                (day.isoformat(),key,pos,"passed",rarity._json(receipt),_stamp(last_at)))
        if end==n:
            connection.execute("UPDATE daily_rounds SET completed_at=? WHERE day=? AND participant_key=?",
                (_stamp(last_at),day.isoformat(),key))
        return
    if deadline is None or instant<deadline:
        return
    if challenge["policy"]==QUESTION_POLICY:
        midnight=datetime.combine(day+timedelta(days=1),time.min,IST)
        n=len(challenge["slots"])
        for pos in range(len(picks)+1,n+1):
            if instant<deadline:
                return
            slot=challenge["slots"][pos-1]
            receipt={"status":"timed_out","question_id":slot["question_id"],
                     "question_version":slot["question_version"],
                     "points":0 if slot["ranked"] else None}
            # Keep the original SQLite schema; the receipt distinguishes automatic timeouts from skips.
            connection.execute("INSERT INTO daily_picks(day,participant_key,position,outcome,receipt,resolved_at) VALUES(?,?,?,?,?,?)",
                               (day.isoformat(),key,pos,"passed",rarity._json(receipt),_stamp(deadline)))
            if pos==n:
                break
            deadline=min(deadline+timedelta(seconds=challenge["question_duration_seconds"]),midnight)
    connection.execute("UPDATE daily_rounds SET completed_at=? WHERE day=? AND participant_key=?",
                       (_stamp(deadline),day.isoformat(),key))


def _card(connection,challenge,day,key,locale,instant):
    round_row=_round(connection,day,key)
    if round_row is None:
        return {**_public(challenge,day),"status":"not_started"}
    picks=_picks(connection,day,key)
    if [r["position"] for r in picks]!=list(range(1,len(picks)+1)) or len(picks)>len(challenge["slots"]):
        raise ValueError("Invalid round progress")
    progress=[]
    for pick in picks:
        receipt=_localized_receipt(json.loads(pick["receipt"]),locale)
        outcome="timed_out" if pick["outcome"]=="passed" and receipt.get("status")=="timed_out" else pick["outcome"]
        progress.append({"position":pick["position"],"outcome":outcome,**receipt})
        gem = challenge["slots"][pick["position"] - 1].get("gem")
        if gem:
            progress[-1]["gem"] = gem
    n=len(challenge["slots"])
    deadline=_deadline(connection,challenge,day,round_row,picks)
    complete=round_row["completed_at"] is not None
    timed_out=complete and len(picks)<n and deadline is not None and datetime.fromisoformat(round_row["completed_at"])==deadline
    if (len(picks)==n and not complete) or (complete and len(picks)<n and not timed_out):
        raise ValueError("Inconsistent round completion")
    ranked=sum(s["ranked"] for s in challenge["slots"])
    accepted=sum(p["outcome"]=="accepted" for p in progress)
    points=sum((p.get("rarity",{}).get("points") or 0) for p in progress)
    missed=n-len(picks) if timed_out else 0
    if missed:
        progress.extend({"position":pos,"outcome":"timed_out","status":"timed_out",
                         "points":0 if challenge["slots"][pos-1]["ranked"] else None}
                        for pos in range(len(picks)+1,n+1))
    # Historical scorecards also need the exact frozen prompt for the descent log.
    # Never include the unplayed prompts during an active round.
    for item in progress:
        slot=challenge["slots"][item["position"]-1]
        if "prompt" in slot and "category" in slot:
            item["prompt"]=slot["prompt"]
            item["category"]=slot["category"]
        else:
            _,_,question=_slot(connection,challenge,item["position"])
            item["prompt"]=question["prompt"]
            item["category"]=question["category"]
    card={**_public(challenge,day),"status":"completed" if complete else "in_progress",
          "resolved":len(picks),"accepted":accepted,"passed":sum(p["outcome"]=="passed" for p in progress),"timed_out":sum(p["outcome"]=="timed_out" for p in progress),
          "deadline_at":_stamp(deadline) if deadline is not None else None,
          "remaining_seconds":(0 if complete else max(0,math.ceil((deadline-instant).total_seconds()))) if deadline is not None else (0 if complete and challenge["policy"] in {QUESTION_POLICY,DAILY_POLICY} else None),
          "unranked_accepted":sum(p["outcome"]=="accepted" and p["rarity"]["points"] is None for p in progress),
          "total_points":points if ranked else None,"started_at":round_row["started_at"],
          "completed_at":round_row["completed_at"],"results":progress}
    if challenge["policy"]==DAILY_POLICY:
        for item in progress:
            item.update(game_reward(item["outcome"],item.get("rarity"),item.get("estimated_rarity"),item.get("game_rarity")))
        card["game_score"]=sum(p["game_points"] for p in progress)
        card["starter_answers"]=sum(p["points_basis"]=="starter" for p in progress)
        card["estimated_answers"]=sum(p["points_basis"]=="estimate" for p in progress)
        card["blended_answers"]=sum(p["points_basis"]=="blended" for p in progress)
        card["phase"]="complete" if complete else "reveal" if deadline is None else "question"
        if not complete and deadline is None:
            card["next_position"]=len(picks)+1
    if not complete:
        if challenge["policy"]!=DAILY_POLICY or deadline is not None:
            card["current_question"]=_active_question(connection,challenge,len(picks)+1)
    else:
        glyphs="".join(GLYPHS[(p.get("game_rarity") or p.get("estimated_rarity") or p["rarity"])["tier_id"]] if p["outcome"]=="accepted" else GLYPHS[p["outcome"]] for p in progress)
        card["completion_reason"]="timeout" if timed_out or progress[-1]["outcome"]=="timed_out" else "all_resolved"
        point_line=f"{points} points · {ranked}/{n} ranked" if ranked else "Unranked · collecting answers"
        if challenge["policy"]==DAILY_POLICY:
            point_line=f'{card["game_score"]} game points · {card["starter_answers"]} starter · {card["estimated_answers"]} estimated'
            if card["blended_answers"]:
                point_line+=f' · {card["blended_answers"]} calibrating'
            point_line+=f" · {ranked}/{n} ranked"
        card["qualifies_for_streak"]=accepted>0
        card["share_text"]=f"Drifted · {day.isoformat()}\n{glyphs}\n{accepted}/{n} correct · {point_line}"
    return card

def start(db,catalog,participant,*,locale="mixed",now=None,policy=DAILY_POLICY):
    """Start or resume today's challenge, publishing its default only once."""
    key=rarity._participant(participant)
    rarity._locale(locale)
    instant=_clock(now)
    day=instant.date()
    with _connect(db) as connection:
        connection.execute("BEGIN IMMEDIATE")
        challenge=_publish(connection,catalog,day,None,instant,policy)
        connection.execute("INSERT OR IGNORE INTO daily_rounds(day,participant_key,started_at) VALUES(?,?,?)",
                           (day.isoformat(),key,_stamp(instant)))
        if challenge["policy"]==DAILY_POLICY:
            row=_round(connection,day,key)
            connection.execute("INSERT OR IGNORE INTO daily_windows(day,participant_key,position,opened_at) VALUES(?,?,1,?)",
                (day.isoformat(),key,row["started_at"]))
        _expire(connection,challenge,day,key,instant)
        return _card(connection,challenge,day,key,locale,instant)

def game_reward(outcome, measured, estimate=None, calibrated=None):
    """Game points are separate from frequency data. Starter points never become rarity."""
    if outcome!="accepted":
        return {"game_points":0,"points_basis":"none"}
    if calibrated is not None:
        return {"game_points":calibrated["points"]//10,"points_basis":"blended"}
    if measured is not None and measured.get("points") is not None:
        return {"game_points":measured["points"]//10,"points_basis":"rarity"}
    if estimate is not None:
        return {"game_points":estimate["points"]//10,"points_basis":"estimate"}
    return {"game_points":STARTER_POINTS,"points_basis":"starter"}

def advance(db,challenge_id,participant,position,*,locale="mixed",now=None):
    """Open exactly the next question; retries never restart an open timer."""
    key=rarity._participant(participant)
    rarity._locale(locale)
    if type(position) is not int or not 1<=position<=MAX_QUESTIONS:
        raise ValueError("Invalid question position")
    instant=_clock(now)
    day=instant.date()
    with _connect(db) as connection:
        connection.execute("BEGIN IMMEDIATE")
        challenge=_load_challenge(connection,day)
        if challenge is None or _round(connection,day,key) is None:
            raise ValueError("Start today's round first")
        if challenge["challenge_id"]!=challenge_id:
            raise ValueError("Challenge is not today's active challenge")
        if challenge["policy"]!=DAILY_POLICY:
            raise ValueError("Resolve the current question first")
        _expire(connection,challenge,day,key,instant)
        picks=_picks(connection,day,key)
        if position>len(challenge["slots"]):
            raise ValueError("Question position is outside this challenge")
        if position>len(picks)+1:
            raise ValueError("Resolve the current question first")
        if position==len(picks)+1 and not _round(connection,day,key)["completed_at"]:
            connection.execute("INSERT OR IGNORE INTO daily_windows(day,participant_key,position,opened_at) VALUES(?,?,?,?)",
                (day.isoformat(),key,position,_stamp(instant)))
        return _card(connection,challenge,day,key,locale,instant)

def scorecard(db,participant,day=None,*,locale="mixed",now=None):
    key=rarity._participant(participant)
    rarity._locale(locale)
    instant=_clock(now)
    day=instant.date() if day is None else _parse_day(day)
    if day>instant.date():
        raise ValueError("Future scorecards are unavailable")
    with _connect(db) as connection:
        connection.execute("BEGIN IMMEDIATE")
        challenge=_load_challenge(connection,day)
        if challenge is None:
            return {"date":day.isoformat(),"status":"not_published",**_window(day)}
        _expire(connection,challenge,day,key,instant)
        card=_card(connection,challenge,day,key,locale,instant)
        if day<instant.date() and card["status"]=="in_progress":
            card["status"]="expired"
            card.pop("current_question",None)
        return card

def _resolve(db,challenge_id,participant,position,raw,skip,locale,now):
    key=rarity._participant(participant)
    rarity._locale(locale)
    if type(position) is not int or not 1<=position<=MAX_QUESTIONS:
        raise ValueError("Invalid question position")
    instant=_clock(now)
    day=instant.date()
    with _connect(db) as connection:
        connection.execute("BEGIN IMMEDIATE")
        challenge=_load_challenge(connection,day)
        if challenge is None or _round(connection,day,key) is None:
            raise ValueError("Start today's round first")
        if challenge["challenge_id"]!=challenge_id:
            raise ValueError("Challenge is not today's active challenge")
        if position>len(challenge["slots"]):
            raise ValueError("Question position is outside this challenge")
        _expire(connection,challenge,day,key,instant)
        picks=_picks(connection,day,key)
        if position>len(picks) and _round(connection,day,key)["completed_at"] is not None:
            return {"submission_status":"time_expired","scorecard":_card(connection,challenge,day,key,locale,instant)}
        if position<=len(picks):
            old=picks[position-1]
            prior=json.loads(old["receipt"])
            if prior.get("status")=="timed_out":
                return {"submission_status":"time_expired","scorecard":_card(connection,challenge,day,key,locale,instant)}
            repeat=skip and old["outcome"]=="passed"
            if not skip and old["outcome"]=="accepted":
                _,payload,q=_slot(connection,challenge,position)
                match=AnswerMatcher(payload["catalog"]).validate(q["id"],raw)
                repeat=match["status"]=="accepted" and match["answer"]["id"]==prior["answer"]["id"]
            return {"submission_status":"duplicate" if repeat else "already_resolved",
                    "scorecard":_card(connection,challenge,day,key,locale,instant)}
        if position!=len(picks)+1:
            raise ValueError("Resolve the current question first")
        if challenge["policy"]==DAILY_POLICY and _deadline(connection,challenge,day,_round(connection,day,key),picks) is None:
            raise ValueError("Resolve the current question first")
        slot,payload,q=_slot(connection,challenge,position)
        if skip:
            outcome="passed"
            result={"status":"passed","question_id":q["id"],"question_version":q["version"],
                    "points":0 if slot["ranked"] else None}
        else:
            match=AnswerMatcher(payload["catalog"]).validate(q["id"],raw)
            if match["status"]!="accepted":
                return {"submission_status":"unresolved","match":match,
                        "scorecard":_card(connection,challenge,day,key,locale,instant)}
            outcome="accepted"
            result=rarity._accepted_receipt(connection,payload,q,slot["snapshot_id"],key,match)
            estimate=slot.get("recognition_estimates",{}).get(match["answer"]["id"])
            if result["rarity"]["points"] is None and estimate is not None:
                result["estimated_rarity"]=estimate
            elif slot.get("reward_policy")==estimates.CALIBRATION_POLICY:
                calibrated=estimates.calibrated_receipt(result["rarity"],estimate)
                if calibrated is not None:
                    result["game_rarity"]=calibrated
        connection.execute("INSERT INTO daily_picks(day,participant_key,position,outcome,receipt,resolved_at) VALUES(?,?,?,?,?,?)",
                           (day.isoformat(),key,position,outcome,rarity._json(result),_stamp(instant)))
        if position==len(challenge["slots"]):
            connection.execute("UPDATE daily_rounds SET completed_at=? WHERE day=? AND participant_key=?",
                               (_stamp(instant),day.isoformat(),key))
        return {"submission_status":outcome,"scorecard":_card(connection,challenge,day,key,locale,instant)}

def answer(db,challenge_id,participant,position,raw,*,locale="mixed",now=None):
    return _resolve(db,challenge_id,participant,position,raw,False,locale,now)

def pass_question(db,challenge_id,participant,position,*,locale="mixed",now=None):
    return _resolve(db,challenge_id,participant,position,None,True,locale,now)

def report(db,reviews_db,challenge_id,participant,position,raw,*,source="",note="",now=None):
    """Challenge the current frozen question rather than mutable live data."""
    from . import reviews
    key=rarity._participant(participant)
    if type(position) is not int or not 1<=position<=MAX_QUESTIONS:
        raise ValueError("Invalid question position")
    instant=_clock(now)
    day=instant.date()
    with _connect(db) as connection:
        connection.execute("BEGIN IMMEDIATE")
        challenge=_load_challenge(connection,day)
        if challenge is None or _round(connection,day,key) is None:
            raise ValueError("Start today's round first")
        if challenge["challenge_id"]!=challenge_id:
            raise ValueError("Challenge is not today's active challenge")
        if challenge["policy"] in {QUESTION_POLICY,DAILY_POLICY}:
            _expire(connection,challenge,day,key,instant)
        if position!=len(_picks(connection,day,key))+1 or position>len(challenge["slots"]):
            raise ValueError("Reports must target the unresolved current question")
        if challenge["policy"]==DAILY_POLICY and _deadline(connection,challenge,day,_round(connection,day,key),_picks(connection,day,key)) is None:
            raise ValueError("Reports must target the unresolved current question")
        _,payload,q=_slot(connection,challenge,position)
    return reviews.submit(reviews_db,payload["catalog"],q["id"],raw,source=source,note=note)

def _completed_rounds(connection,key,instant):
    """Finalize elapsed windows with the normal engine rules, then list own completed dives."""
    day=instant.date()
    pending=connection.execute("SELECT day FROM daily_rounds WHERE participant_key=? AND completed_at IS NULL AND day<=?",
                               (key,day.isoformat())).fetchall()
    for row in pending:
        round_day=date.fromisoformat(row["day"])
        challenge=_load_challenge(connection,round_day)
        _expire(connection,challenge,round_day,key,instant)
    return connection.execute("""SELECT r.day, EXISTS(
            SELECT 1 FROM daily_picks p WHERE p.day=r.day AND p.participant_key=r.participant_key
            AND p.outcome='accepted') AS qualifies
            FROM daily_rounds r WHERE r.participant_key=? AND r.completed_at IS NOT NULL AND r.day<=?
            ORDER BY r.day""",(key,day.isoformat())).fetchall()


def _streak_summary(rows,day):
    qualified=[date.fromisoformat(r["day"]) for r in rows if r["qualifies"]]
    best=run=0
    previous=None
    for d in qualified:
        run=run+1 if previous is not None and d-previous==timedelta(days=1) else 1
        best=max(best,run)
        previous=d
    days=set(qualified)
    cursor=day if day in days else day-timedelta(days=1)
    current=0
    while cursor in days:
        current+=1
        cursor-=timedelta(days=1)
    return {"date":day.isoformat(),"timezone":TIMEZONE_NAME,"current_streak":current,"best_streak":best,
            "completed_rounds":len(rows),"qualifying_days":len(qualified),
            "last_qualifying_day":qualified[-1].isoformat() if qualified else None}


def streak(db,participant,*,now=None):
    key=rarity._participant(participant)
    instant=_clock(now)
    with _connect(db) as connection:
        connection.execute("BEGIN IMMEDIATE")
        rows=_completed_rounds(connection,key,instant)
    return _streak_summary(rows,instant.date())
