"""Frequency-based scoring with immutable reference populations.

This is a trusted local engine, not an authenticated public player service.
Only strict, canonical matches contribute a single observation per participant
and question fingerprint. Scores use a frozen reference population.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .catalog import question_fingerprint
from .match import AnswerMatcher

POLICY_ID = "frequency-wilson-v1"
MIN_SAMPLE = 100
Z = 1.96
# Ordered from most common to rarest; thresholds use the unrounded upper bound.
TIERS = (
    ("common", 0.20, 100),
    ("familiar", 0.08, 250),
    ("rare", 0.03, 500),
    ("deep_cut", 0.01, 750),
    ("kodi", 0.00, 1000),
)
TIER_IDS = tuple(t[0] for t in TIERS)
# Stable scoring IDs are independent of presentation language. These colloquial
# copy suggestions are intentionally editable and pending native-speaker review.
LABELS = {
    "mixed": {
        "common": ("Meh, da!", "ta"),
        "familiar": ("Parledu!", "te"),
        "rare": ("Adipoli, chetta!", "ml"),
        "deep_cut": ("Sakkath, guru!", "kn"),
        "kodi": ("Oru kodi!", "ta"),
        "unranked": ("Konjam wait pannunga!", "ta"),
    },
    "ta": {
        "common": ("சுமாரு தான்!", "ta"), "familiar": ("பரவாயில்லை!", "ta"),
        "rare": ("அடடா!", "ta"), "deep_cut": ("வேற லெவல்!", "ta"),
        "kodi": ("ஒரு கோடி!", "ta"), "unranked": ("இன்னும் கொஞ்சம் காத்திருங்க!", "ta"),
    },
    "ml": {
        "common": ("കുഴപ്പമില്ല!", "ml"), "familiar": ("കൊള്ളാം!", "ml"),
        "rare": ("അടിപൊളി, ചേട്ടാ!", "ml"), "deep_cut": ("പൊളിച്ചു!", "ml"),
        "kodi": ("ഒരു കോടി!", "ml"), "unranked": ("കുറച്ച് കൂടി കാത്തിരിക്കൂ!", "ml"),
    },
    "te": {
        "common": ("సాదాసీదా!", "te"), "familiar": ("పర్లేదు!", "te"),
        "rare": ("అదిరింది!", "te"), "deep_cut": ("కేక, గురూ!", "te"),
        "kodi": ("కోటి!", "te"), "unranked": ("ఇంకొంచెం ఆగండి!", "te"),
    },
    "kn": {
        "common": ("ಪರವಾಗಿಲ್ಲ!", "kn"), "familiar": ("ಚೆನ್ನಾಗಿದೆ!", "kn"),
        "rare": ("ಸೂಪರ್!", "kn"), "deep_cut": ("ಸಕ್ಕತ್, ಗುರು!", "kn"),
        "kodi": ("ಒಂದು ಕೋಟಿ!", "kn"), "unranked": ("ಇನ್ನೂ ಸ್ವಲ್ಪ ಕಾಯಿರಿ!", "kn"),
    },
    "en": {
        "common": ("Common", "en"), "familiar": ("Familiar", "en"),
        "rare": ("Rare", "en"), "deep_cut": ("Deep cut", "en"),
        "kodi": ("Jackpot!", "en"), "unranked": ("Collecting answers", "en"),
    },
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS rarity_votes (
    question_id TEXT NOT NULL,
    fingerprint TEXT NOT NULL,
    question_version INTEGER NOT NULL,
    participant_key TEXT NOT NULL,
    answer_id TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    PRIMARY KEY(question_id, fingerprint, participant_key)
);
CREATE INDEX IF NOT EXISTS rarity_vote_scope
ON rarity_votes(question_id, fingerprint, answer_id);
CREATE TABLE IF NOT EXISTS rarity_snapshots (
    id TEXT PRIMARY KEY,
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS rarity_plays (
    snapshot_id TEXT NOT NULL REFERENCES rarity_snapshots(id),
    participant_key TEXT NOT NULL,
    answer_id TEXT NOT NULL,
    result TEXT NOT NULL,
    played_at TEXT NOT NULL,
    PRIMARY KEY(snapshot_id, participant_key)
);
"""

def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def _digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def _participant(value):
    # The caller must supply a stable opaque ID, not a name/email/phone number.
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,128}",value):
        raise ValueError("Use a stable opaque participant ID of 8–128 letters, digits, hyphens or underscores")
    return _digest("tea-kadai-participant-v1:"+value)

def _locale(locale):
    if not isinstance(locale,str) or locale not in LABELS:
        raise ValueError("Unknown rarity locale")

def _with_label(result, locale):
    _locale(locale)
    text, language = LABELS[locale][result["tier_id"]]
    return {**result,"label":text,"label_language":language,"locale":locale}

def tier_guide(locale="mixed"):
    _locale(locale)
    return {"policy_id":POLICY_ID,"minimum_observations":MIN_SAMPLE,
            "tiers":[_with_label({"tier_id":tier,"points":pts,"minimum_upper_share":lower},locale)
                     for tier,lower,pts in TIERS],
            "unranked":_with_label({"tier_id":"unranked","points":None},locale)}

def score(count, total, *, locale="mixed"):
    """Use the 95% Wilson interval's upper bound conservatively.

    The observed share is descriptive, not proof of probability in the wider
    population. An unobserved answer is never asserted to have zero likelihood.
    """
    _locale(locale)
    if type(count) is not int or type(total) is not int or not 0 <= count <= total:
        raise ValueError("Invalid frequency counts")
    share = count / total if total else None
    upper = None
    if total:
        z2 = Z * Z
        center = share + z2/(2*total)
        error = Z * math.sqrt(share*(1-share)/total + z2/(4*total*total))
        upper = min(1.0,(center+error)/(1+z2/total))
    tier, pts = "unranked", None
    if total >= MIN_SAMPLE:
        for candidate, lower, points in TIERS:
            if upper >= lower:
                tier, pts = candidate, points
                break
    return _with_label({"policy_id":POLICY_ID,"tier_id":tier,"points":pts,
                        "count":count,"sample_size":total,
                        "observed_share":share,"upper_share":upper},locale)

@contextmanager
def _connect(path):
    path = Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    connection = sqlite3.connect(path,timeout=15)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.executescript(SCHEMA)
        with connection:
            yield connection
    finally:
        connection.close()

def _question(catalog, qid):
    for q in catalog["questions"]:
        if q["id"]==qid:
            return q
    raise ValueError(f"Unknown question: {qid}")

def _counts(connection, q, fingerprint):
    counts = {a["id"]:0 for a in q["answers"]}
    for row in connection.execute("""SELECT answer_id,COUNT(*) AS n FROM rarity_votes
            WHERE question_id=? AND fingerprint=? GROUP BY answer_id""",(q["id"],fingerprint)):
        if row["answer_id"] not in counts:
            raise ValueError("Stored observation is outside the question snapshot")
        counts[row["answer_id"]] = row["n"]
    return counts

def _record(connection, q, fingerprint, key, aid):
    row = connection.execute("""SELECT answer_id FROM rarity_votes
        WHERE question_id=? AND fingerprint=? AND participant_key=?""",(q["id"],fingerprint,key)).fetchone()
    if row is not None:
        return "duplicate" if row["answer_id"] == aid else "already_recorded"
    connection.execute("""INSERT INTO rarity_votes
        (question_id,fingerprint,question_version,participant_key,answer_id,recorded_at)
        VALUES(?,?,?,?,?,?)""",(q["id"],fingerprint,q["version"],key,aid,_now()))
    return "recorded"

def record(db, catalog, qid, participant, raw):
    """Collect a single accepted calibration answer; retries do not add votes."""
    q, key = _question(catalog,qid), _participant(participant)
    result = AnswerMatcher(catalog).validate(qid,raw)
    if result["status"]!="accepted":
        return {**result,"record_status":"not_recorded"}
    fingerprint = question_fingerprint(catalog,q)
    with _connect(db) as connection:
        connection.execute("BEGIN IMMEDIATE")
        status = _record(connection,q,fingerprint,key,result["answer"]["id"])
    return {**result,"record_status":status,"question_version":q["version"]}

def stats(db, catalog, qid):
    """Operator-only live reference counts; not a player answer-reveal API."""
    q = _question(catalog,qid)
    fingerprint = question_fingerprint(catalog,q)
    with _connect(db) as connection:
        counts = _counts(connection,q,fingerprint)
    return {"question_id":qid,"question_version":q["version"],"fingerprint":fingerprint,
            "sample_size":sum(counts.values()),"counts":counts}

def _freeze(connection, catalog, qid):
    """Freeze within the caller's transaction (daily publication is atomic)."""
    q = _question(catalog,qid)
    fingerprint = question_fingerprint(catalog,q)
    counts = _counts(connection,q,fingerprint)
    frozen_catalog = {"questions":[q],"sources":{sid:catalog["sources"][sid] for sid in q["source_ids"]}}
    payload = {"policy_id":POLICY_ID,"fingerprint":fingerprint,"catalog":frozen_catalog,"counts":counts}
    encoded = _json(payload)
    sid = _digest(encoded)
    connection.execute("INSERT OR IGNORE INTO rarity_snapshots(id,payload,created_at) VALUES(?,?,?)",(sid,encoded,_now()))
    return {"snapshot_id":sid,"question_id":qid,"question_version":q["version"],
            "sample_size":sum(counts.values()),"policy_id":POLICY_ID,
            "ranked":sum(counts.values())>=MIN_SAMPLE}

def freeze(db, catalog, qid):
    """Freeze counts and the exact matching rules/data used at scoring time."""
    with _connect(db) as connection:
        connection.execute("BEGIN IMMEDIATE")
        return _freeze(connection,catalog,qid)

def _load(connection, sid):
    row = connection.execute("SELECT payload FROM rarity_snapshots WHERE id=?",(sid,)).fetchone()
    if row is None:
        raise ValueError("Unknown rarity snapshot")
    encoded = row["payload"]
    if _digest(encoded) != sid:
        raise ValueError("Rarity snapshot integrity check failed")
    payload = json.loads(encoded)
    if payload["policy_id"]!=POLICY_ID:
        raise ValueError("Unsupported scoring policy for snapshot")
    catalog = payload["catalog"]
    q = catalog["questions"][0]
    if question_fingerprint(catalog,q)!=payload["fingerprint"]:
        raise ValueError("Question fingerprint mismatch")
    counts = payload["counts"]
    if set(counts)!={a["id"] for a in q["answers"]} or any(type(v) is not int or v<0 for v in counts.values()):
        raise ValueError("Invalid snapshot reference counts")
    return payload,q

def snapshot_info(db,sid):
    with _connect(db) as connection:
        payload,q = _load(connection,sid)
    total = sum(payload["counts"].values())
    return {"snapshot_id":sid,"question_id":q["id"],"question_version":q["version"],
            "policy_id":payload["policy_id"],"sample_size":total,"ranked":total>=MIN_SAMPLE,
            "counts":payload["counts"]}

def _accepted_receipt(connection,payload,q,sid,key,match):
    """Common scoring/observation primitive for standalone and daily plays."""
    aid = match["answer"]["id"]
    counts = payload["counts"]
    rarity = score(counts[aid],sum(counts.values()),locale="mixed")
    for field in ("label","label_language","locale"):
        rarity.pop(field)
    status = _record(connection,q,payload["fingerprint"],key,aid)
    return {**match,"snapshot_id":sid,"question_id":q["id"],"question_version":q["version"],
            "record_status":status,"rarity":rarity}

def play(db, sid, participant, raw, *, locale="mixed"):
    """Award at most one accepted pick per participant per frozen snapshot.

    A returned score never includes the player's newly recorded observation.
    Retries return the stored numerical outcome; language can be changed.
    """
    key = _participant(participant)
    _locale(locale)
    with _connect(db) as connection:
        connection.execute("BEGIN IMMEDIATE")
        payload,q = _load(connection,sid)
        prior = connection.execute("SELECT answer_id,result FROM rarity_plays WHERE snapshot_id=? AND participant_key=?",
                                   (sid,key)).fetchone()
        match = AnswerMatcher(payload["catalog"]).validate(q["id"],raw)
        if prior is not None:
            if match["status"]=="accepted" and match["answer"]["id"]==prior["answer_id"]:
                stored = json.loads(prior["result"])
                stored["rarity"] = _with_label(stored["rarity"],locale)
                return {**stored,"play_status":"duplicate"}
            return {"status":"already_played","play_status":"already_played","snapshot_id":sid}
        if match["status"]!="accepted":
            return {**match,"play_status":"not_recorded","snapshot_id":sid}
        aid = match["answer"]["id"]
        result = _accepted_receipt(connection,payload,q,sid,key,match)
        rarity = result["rarity"]
        connection.execute("INSERT INTO rarity_plays(snapshot_id,participant_key,answer_id,result,played_at) VALUES(?,?,?,?,?)",
                           (sid,key,aid,_json(result),_now()))
    return {**result,"rarity":_with_label(rarity,locale),"play_status":"recorded"}
