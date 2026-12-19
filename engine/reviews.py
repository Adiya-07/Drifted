"""Local moderation queue and safe staging of reviewed answer corrections.

The SQLite file is private working state. Only approved evidence-backed
catalog changes (not player notes, votes, or pending reports) are exported.
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
import sqlite3
import tempfile
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .catalog import build_catalog, normalize, read_csv, require_id
from .corrections import COLUMNS, evidence_url
from .match import AnswerMatcher

DECISIONS = {"alias", "missing", "reject"}
STATES = {"pending", "approved_alias", "approved_missing", "rejected"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS reports (
    id TEXT PRIMARY KEY,
    question_id TEXT NOT NULL,
    question_version INTEGER NOT NULL,
    fingerprint TEXT NOT NULL,
    label TEXT NOT NULL,
    normalized TEXT NOT NULL,
    match_status TEXT NOT NULL,
    match_result TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'pending',
    occurrences INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    decision TEXT,
    decided_at TEXT,
    UNIQUE(question_id, fingerprint, normalized)
);
CREATE TABLE IF NOT EXISTS submissions (
    id INTEGER PRIMARY KEY,
    report_id TEXT NOT NULL REFERENCES reports(id),
    label TEXT NOT NULL,
    evidence_url TEXT NOT NULL,
    note TEXT NOT NULL,
    UNIQUE(report_id, label, evidence_url, note)
);
"""


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _question(catalog, qid):
    for q in catalog["questions"]:
        if q["id"] == qid:
            return q
    raise ValueError(f"Unknown question: {qid}")


def fingerprint(catalog, q):
    sources = {sid: catalog["sources"][sid] for sid in q["source_ids"]}
    return hashlib.sha256(_json({"question":q,"sources":sources}).encode("utf-8")).hexdigest()


def _text(value, max_length, field, *, required=False):
    if not isinstance(value, str):
        raise ValueError(f"Invalid {field}")
    value = value.strip()
    if (required and not value) or len(value) > max_length or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError(f"Invalid {field}; maximum {max_length} characters, no control characters")
    return value


@contextmanager
def _db(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=15)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.executescript(SCHEMA)
        with connection:
            yield connection
    finally:
        connection.close()


def _report(connection, rid):
    row = connection.execute("SELECT * FROM reports WHERE id=?", (rid,)).fetchone()
    if row is None:
        raise ValueError("Unknown report ID")
    report = dict(row)
    report["match_result"] = json.loads(report["match_result"])
    report["decision"] = json.loads(report["decision"]) if report["decision"] else None
    report["submissions"] = [dict(r) for r in connection.execute(
        "SELECT label,evidence_url,note FROM submissions WHERE report_id=? ORDER BY id", (rid,))]
    return report


def submit(db, catalog, qid, label, *, source="", note=""):
    """Return a durable receipt; repeats are occurrences, never distinct voters."""
    q = _question(catalog, qid)
    label = _text(label, 120, "answer", required=True)
    note = _text(note, 500, "note")
    source = evidence_url(source) if source else ""
    match = AnswerMatcher(catalog).validate(qid, label)
    if match["status"] not in {"not_found", "confirm", "ambiguous"}:
        raise ValueError("Only unresolved, valid answers can be reported")
    key, stamp = normalize(label), fingerprint(catalog,q)
    now = _now()
    with _db(db) as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute("SELECT id FROM reports WHERE question_id=? AND fingerprint=? AND normalized=?",
                                 (qid,stamp,key)).fetchone()
        duplicate = row is not None
        if duplicate:
            rid = row["id"]
            connection.execute("UPDATE reports SET occurrences=occurrences+1,last_seen=? WHERE id=?", (now,rid))
        else:
            rid = uuid.uuid4().hex
            connection.execute("""INSERT INTO reports
                (id,question_id,question_version,fingerprint,label,normalized,match_status,match_result,created_at,last_seen)
                VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (rid,qid,q["version"],stamp,label,key,match["status"],_json(match),now,now))
        connection.execute("INSERT OR IGNORE INTO submissions(report_id,label,evidence_url,note) VALUES (?,?,?,?)",
                           (rid,label,source,note))
        result = _report(connection,rid)
    return {"report_id":rid,"state":result["state"],"duplicate":duplicate,"occurrences":result["occurrences"],
            "match_status":result["match_status"],"question_version":q["version"]}


def get_report(db, rid, catalog=None):
    with _db(db) as connection:
        report = _report(connection,rid)
    if catalog is not None:
        _publication_status(report,catalog)
    return report


def list_reports(db, state="pending", catalog=None):
    if state not in STATES | {"all"}:
        raise ValueError("Unknown report state")
    with _db(db) as connection:
        sql = "SELECT id FROM reports"
        params = ()
        if state != "all":
            sql += " WHERE state=?"
            params = (state,)
        rows = connection.execute(sql+" ORDER BY occurrences DESC,created_at,id",params).fetchall()
        reports = [_report(connection,row["id"]) for row in rows]
    for report in reports:
        if catalog is not None:
            _publication_status(report,catalog)
    return reports


def _publication_status(report, catalog):
    try:
        q = _question(catalog,report["question_id"])
    except ValueError:
        report["catalog_status"] = "stale"
        return
    report["catalog_status"] = "current" if fingerprint(catalog,q)==report["fingerprint"] else "stale"
    decision = report["decision"]
    if decision and decision["kind"] in {"alias","missing"}:
        result = AnswerMatcher(catalog).validate(q["id"],report["label"])
        sid = "correction-"+report["id"]
        # A match alone is not proof our correction was published.
        if (q["version"] > report["question_version"] and sid in q["source_ids"]
                and sid in catalog["sources"] and result["status"]=="accepted"
                and result["answer"]["id"]==decision["answer_id"]):
            report["catalog_status"] = "applied"


def _append(path, fields, row):
    exists = path.exists()
    with path.open("a",encoding="utf-8",newline="") as handle:
        writer = csv.writer(handle,lineterminator="\n")
        if not exists:
            writer.writerow(fields)
        writer.writerow(row)


def _plan(report, catalog, kind, target, proposal, source, reason):
    if kind not in DECISIONS:
        raise ValueError("Unknown review decision")
    q = _question(catalog,report["question_id"])
    if fingerprint(catalog,q) != report["fingerprint"]:
        raise ValueError("Report is stale; submit against the current question version")
    reason = _text(reason,500,"review reason",required=True)
    if kind == "reject":
        if target or proposal:
            raise ValueError("Rejected reports cannot include correction data")
        return {"kind":kind,"reason":reason,"source":evidence_url(source) if source else ""}
    source = evidence_url(source)
    if kind == "alias":
        if proposal or not any(a["id"]==target for a in q["answers"]):
            raise ValueError("Alias must target an existing answer in this question")
        return {"kind":kind,"reason":reason,"source":source,"answer_id":target}
    if target or not isinstance(proposal,dict):
        raise ValueError("Missing answers require a structured proposal, not an alias target")
    if "filmography" in q:
        fid = proposal.get("film_id")
        if not isinstance(fid,str):
            raise ValueError("Missing film ID")
        require_id(fid,"film ID")
        aid = q["id"]+"-"+fid
    else:
        aid = proposal.get("answer_id")
        if not isinstance(aid,str):
            raise ValueError("Missing answer ID")
        require_id(aid,"answer ID")
    if aid in {a["id"] for a in q["answers"]}:
        raise ValueError("Answer already exists; review an alias instead")
    return {"kind":kind,"reason":reason,"source":source,"answer_id":aid,"proposal":proposal}


def _write_missing(staged, q, decision, sid):
    proposal = decision["proposal"]
    if "filmography" not in q:
        if set(proposal) != {"answer_id","canonical_name"}:
            raise ValueError("Geography proposal requires answer_id and canonical_name")
        name = _text(proposal["canonical_name"],120,"canonical name",required=True)
        if not normalize(name):
            raise ValueError("Empty canonical name")
        _append(staged/"answers.csv", ("answer_id","question_id","canonical_name","source_ids"),
                (decision["answer_id"],q["id"],name,sid))
        return
    spec = q["filmography"]
    fid, role = proposal["film_id"], proposal.get("credit_kind")
    if role not in spec["credit_kinds"]:
        raise ValueError("Credit is outside the question scope")
    fields = {"film_id","title","release_year","languages","format"}
    films = read_csv(staged/"films.csv",fields)
    existing = next((f for f in films if f["film_id"]==fid),None)
    if existing is not None:
        if set(proposal)!={"film_id","credit_kind"}:
            raise ValueError("Existing film proposals must reuse the film ID without replacing metadata")
        year, langs, fmt = int(existing["release_year"]),existing["languages"].split("|"),existing["format"]
    else:
        if set(proposal) != fields | {"credit_kind"}:
            raise ValueError("New film requires film_id, title, release_year, languages, format and credit_kind")
        name = _text(proposal["title"],120,"film title",required=True)
        year,langs,fmt = (proposal[k] for k in ("release_year","languages","format"))
        if not normalize(name) or type(year) is not int or not isinstance(langs,list) or not langs or not all(
                isinstance(lang,str) and lang and lang==lang.strip() and "|" not in lang and len(lang)<=50 for lang in langs):
            raise ValueError("Invalid film metadata")
        if len(set(langs))!=len(langs):
            raise ValueError("Duplicate language")
        # Prefer reuse, even if a second person proposed a variant language ordering.
        for old in films:
            if normalize(old["title"])==normalize(name) and int(old["release_year"])==year:
                raise ValueError("Possible existing film; reuse its ID or resolve identity manually")
        _append(staged/"films.csv", ("film_id","title","release_year","languages","format"),
                (fid,name,year,"|".join(sorted(langs)),fmt))
    if fmt!="feature" or not spec["start_year"] <= year <= spec["end_year"] or (
            spec["languages"] and not set(langs).intersection(spec["languages"])):
        raise ValueError("Film is outside the question scope")
    _append(staged/"film_credits.csv",("film_id","person_id","credit_kind","source_ids"),
            (fid,spec["person_id"],role,sid))


DATA_FILES = {"manifest.json","answers.csv","aliases.csv","films.csv",
              "film_credits.csv","film_aliases.csv","corrections.csv","review-template.csv",
              "candidate_reviews.csv","creator_candidate_reviews.csv"}


def _copy_data(data, staged):
    # Do not export a moderator's private queue, notes, temporary files or other
    # local content, even if the working DB is accidentally stored under data/.
    staged.mkdir()
    for name in sorted(DATA_FILES):
        src = data/name
        if src.is_symlink():
            raise ValueError("Source dataset must not contain symlinked files")
        if src.is_file():
            shutil.copyfile(src,staged/name)
    src = data/"candidates"
    if src.is_symlink():
        raise ValueError("Source dataset must not contain symlinked candidates")
    if src.is_dir():
        dest = staged/"candidates"
        dest.mkdir()
        for file in sorted(src.glob("*-candidates.json")):
            if file.is_symlink():
                raise ValueError("Source dataset must not contain symlinked candidates")
            if file.is_file():
                shutil.copyfile(file,dest/file.name)


def _materialize(data, staged, report, decision):
    """Build a candidate copy and verify all effects before it is usable."""
    before = build_catalog(data)
    q = _question(before,report["question_id"])
    if fingerprint(before,q)!=report["fingerprint"]:
        raise ValueError("Report is stale; submit against the current question version")
    if decision["kind"] not in {"alias","missing"}:
        raise ValueError("Only approved corrections can be staged")
    initial = AnswerMatcher(before,allow_unreviewed_aliases=True).validate(q["id"],report["label"])
    if initial["status"]=="ambiguous" or (initial["status"]=="accepted"
            and initial["answer"]["id"]!=decision["answer_id"]):
        raise ValueError("Correction would override an existing or ambiguous answer")
    _copy_data(data,staged)
    if build_catalog(staged)!=before:
        raise ValueError("Source data changed while staging; retry against a stable snapshot")
    path = staged/"manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    sid = "correction-"+report["id"]
    if sid in manifest["sources"]:
        raise ValueError("Correction already recorded")
    manifest["sources"][sid] = {"url":decision["source"],"publisher":"Moderator-reviewed source",
                               "kind":"answer_correction"}
    spec = next(x for x in manifest["questions"] if x["id"]==q["id"])
    spec["source_ids"].append(sid)
    spec["version"] += 1
    if decision["kind"]=="missing":
        _write_missing(staged,q,decision,sid)
        spec["expected_answers"] += 1
    path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    _append(staged/"corrections.csv",COLUMNS,(report["id"],q["id"],spec["version"],
            decision["kind"],decision["answer_id"],report["label"],sid))
    after = build_catalog(staged)
    updated = _question(after,q["id"])
    old_ids = {a["id"] for a in q["answers"]}
    new_ids = {a["id"] for a in updated["answers"]}
    expected = old_ids | ({decision["answer_id"]} if decision["kind"]=="missing" else set())
    if new_ids != expected:
        raise ValueError("Correction unexpectedly changes answer identities")
    for old in before["questions"]:
        if old["id"]!=q["id"] and _question(after,old["id"])!=old:
            raise ValueError("Correction changes another question; resolve shared credit scopes manually")
    strict_before, strict_after = AnswerMatcher(before),AnswerMatcher(after)
    play_before, play_after = AnswerMatcher(before,allow_unreviewed_aliases=True),AnswerMatcher(after,allow_unreviewed_aliases=True)
    # Check prior accepted canonical and alias forms, including suffix queries.
    # Existing ambiguity may remain, but no previously accepted input may be stolen.
    for old in q["answers"]:
        for label in [old["name"]]+[a["text"] for a in old["aliases"]]:
            for text in [label]+[label+" "+suffix for suffix in q.get("suffixes",[])]:
                for a,b in ((strict_before,strict_after),(play_before,play_after)):
                    prev = a.validate(q["id"],text)
                    if prev["status"]=="accepted":
                        curr = b.validate(q["id"],text)
                        if curr["status"]!="accepted" or curr["answer"]["id"]!=prev["answer"]["id"]:
                            raise ValueError("Correction would break a previously accepted answer")
    result = strict_after.validate(q["id"],report["label"])
    play = play_after.validate(q["id"],report["label"])
    if any(r["status"]!="accepted" or r["answer"]["id"]!=decision["answer_id"] for r in (result,play)):
        raise ValueError("Proposed correction does not resolve the submitted answer")
    return {"question_id":q["id"],"old_version":q["version"],"new_version":updated["version"],
            "answer_id":decision["answer_id"],"answer_count":len(updated["answers"]),
            "report_id":report["id"]}


def decide(db,data,rid,kind,*,target="",proposal=None,source="",reason):
    data = Path(data)
    catalog = build_catalog(data)
    with _db(db) as connection:
        connection.execute("BEGIN IMMEDIATE")
        report = _report(connection,rid)
        if report["state"]!="pending":
            raise ValueError("Report already has a final decision")
        decision = _plan(report,catalog,kind,target,proposal,source,reason)
        if kind!="reject":
            with tempfile.TemporaryDirectory() as tmp:
                _materialize(data,Path(tmp)/"data",report,decision)
        state = "rejected" if kind=="reject" else "approved_"+kind
        connection.execute("UPDATE reports SET state=?,decision=?,decided_at=? WHERE id=?",
                           (state,_json(decision),_now(),rid))
    return {"report_id":rid,"state":state,"decision":decision}


def stage(db,data,rid,output):
    """Write a fresh isolated dataset. Never replace the active catalog."""
    data, output = Path(data).resolve(),Path(output).resolve()
    if output==data or data in output.parents or output in data.parents:
        raise ValueError("Stage outside the source data directory")
    if output.exists():
        raise ValueError("Stage destination already exists")
    report = get_report(db,rid)
    if report["state"] not in {"approved_alias","approved_missing"}:
        raise ValueError("Report has no approved correction")
    with tempfile.TemporaryDirectory() as tmp:
        candidate = Path(tmp)/"data"
        result = _materialize(data,candidate,report,report["decision"])
        output.parent.mkdir(parents=True,exist_ok=True)
        output.mkdir(exist_ok=False)
        try:
            shutil.copytree(candidate,output,dirs_exist_ok=True)
        except BaseException:
            shutil.rmtree(output)
            raise
    return {**result,"staged_data":str(output),"publication":"not_published"}
