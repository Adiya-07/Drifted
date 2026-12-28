"""Phase 8.3: explicit membership review and isolated catalog previews.

This editorial tool does not update gameplay data, rarity estimates, daily
snapshots, or player databases. Only existing Culture entities are reusable.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
from copy import deepcopy
import csv
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from engine.catalog import audit, build_catalog, normalize, question_fingerprint
from engine.match import AnswerMatcher
from tools import culture_benchmark as bench
from tools import culture_entities as pilot
from tools import culture_integrity as integrity
from tools.culture_playtest import culture_questions

PROPOSALS = ("proposal_id", "question_id", "question_version", "question_fingerprint",
             "entity_id", "canonical_name", "source_id", "locator", "reason",
             "proposed_by", "proposed_at")
DECISIONS = ("proposal_id", "proposal_sha256", "action", "reviewer", "reviewed_at", "reason")
LEDGER = pilot.PILOT
BASELINE_COMMIT = "520db0cb7543b3ef2a32be29828f505a7fb7b431"


def digest(value):
    return hashlib.sha256(pilot.json_compact(value).encode("utf-8")).hexdigest()


def pair_id(question_id, entity_id):
    return digest([question_id, entity_id])[:32]


def proposal_id(question_id, entity_id):
    return "cmp-" + pair_id(question_id, entity_id)


def answer_id(question_id, entity_id):
    # Stable per question/entity: no spelling or revision in the ID.
    return "culture-member-" + pair_id(question_id, entity_id)


def nonblank(value, label, limit=1000):
    if not isinstance(value, str) or not value.strip() or value != value.strip() or len(value) > limit:
        raise ValueError(f"Invalid {label}")
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError(f"Control character in {label}")
    return value


def valid_date(value):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Use ISO date YYYY-MM-DD")
    return date.fromisoformat(value)


def read_ledgers(folder=LEDGER):
    return (pilot.read_table(folder / "membership-proposals.csv", PROPOSALS),
            pilot.read_table(folder / "membership-decisions.csv", DECISIONS))


def load_context():
    catalog = build_catalog(pilot.DATA)
    links = pilot.read_table(pilot.PILOT / "identity-links.csv", pilot.LINK_COLUMNS)
    tables = {name: pilot.read_table(pilot.PILOT / (name + ".csv"), fields)
              for name, fields in pilot.TABLES.items()}
    integrity.check_frozen(catalog, tables, links)
    report = pilot.check(catalog, tables, pilot.seed_tables(catalog, pilot.DATA, links))
    return pilot.project(catalog, tables), tables, report


def new_proposal(catalog, tables, *, question_id, entity_id, source_id, locator,
                 reason, proposed_by, proposed_at):
    questions = culture_questions(catalog)
    entities = pilot.unique(tables["entities"], "entity_id")
    if question_id not in questions or entity_id not in entities:
        raise ValueError("Choose an existing Culture question and entity")
    q = questions[question_id]
    return dict(proposal_id=proposal_id(question_id, entity_id), question_id=question_id,
                question_version=str(q["version"]),
                question_fingerprint=question_fingerprint(catalog, q),
                entity_id=entity_id, canonical_name=entities[entity_id]["preferred_label"],
                source_id=source_id, locator=locator, reason=reason, proposed_by=proposed_by,
                proposed_at=proposed_at)


def decision_for(proposal, *, action, reviewer, reviewed_at, reason):
    return dict(proposal_id=proposal["proposal_id"], proposal_sha256=digest(proposal),
                action=action, reviewer=reviewer, reviewed_at=reviewed_at, reason=reason)


def evaluate(catalog, tables, proposals, decisions):
    """Validate the ledger and derive status; no automatic proposal approvals."""
    qs = culture_questions(catalog)
    entities = pilot.unique(tables["entities"], "entity_id")
    sources = pilot.unique(tables["sources"], "source_id")
    existing = {(r["question_id"], r["entity_id"]) for r in tables["memberships"]}
    by_id = pilot.unique(proposals, "proposal_id")
    states, previous_date = {}, {}
    for pid, row in by_id.items():
        qid, eid = row["question_id"], row["entity_id"]
        if qid not in qs or eid not in entities:
            raise ValueError("Unknown Culture question or entity")
        q = qs[qid]
        if pid != proposal_id(qid, eid) or (qid, eid) in existing:
            raise ValueError("Invalid proposal identity or existing membership")
        if (row["question_version"] != str(q["version"])
                or row["question_fingerprint"] != question_fingerprint(catalog, q)):
            raise ValueError("Stale proposal: review against current question snapshot")
        name = nonblank(row["canonical_name"], "canonical name", 120)
        if name != entities[eid]["preferred_label"] or not normalize(name):
            raise ValueError("Proposal must use the existing preferred entity label")
        # A registered source alone is not proof. Locator and reason must
        # identify evidence for THIS question, not just the name's existence.
        sid = row["source_id"]
        if sid not in sources or sid not in q["source_ids"]:
            raise ValueError("Evidence source is not registered for the target question")
        nonblank(row["locator"], "evidence locator")
        integrity.validate_locator(row["locator"], sources[sid]["url"])
        nonblank(row["reason"], "proposal scope reasoning")
        nonblank(row["proposed_by"], "proposer", 120)
        previous_date[pid] = valid_date(row["proposed_at"])
        states[pid] = "proposed"

    for row in decisions:
        pid = row["proposal_id"]
        if pid not in by_id or row["proposal_sha256"] != digest(by_id[pid]):
            raise ValueError("Orphan decision or edited proposal after review")
        action, before = row["action"], states[pid]
        # Rejection and exclusion are terminal; verified may subsequently be
        # excluded, but no review can silently reactivate a blocked pair.
        if action not in {"verified", "rejected", "excluded"} or (
                before != "proposed" and not (before == "verified" and action == "excluded")):
            raise ValueError("Illegal membership state transition")
        nonblank(row["reviewer"], "reviewer", 120)
        nonblank(row["reason"], "review reason / evidence assessment")
        reviewed_at = valid_date(row["reviewed_at"])
        if reviewed_at < previous_date[pid]:
            raise ValueError("Decision predates proposal or previous decision")
        previous_date[pid] = reviewed_at
        states[pid] = action
    return states


def preview(catalog, tables, proposals, decisions):
    """Materialize verified additions only; every change remains unranked/offline."""
    states = evaluate(catalog, tables, proposals, decisions)
    candidate = deepcopy(catalog)
    qs = culture_questions(candidate)
    used_ids = {a["id"] for q in candidate["questions"] for a in q["answers"]}
    additions = defaultdict(list)
    # Include pending aliases in the collision guard, not just live aliases.
    occupied = {qid: {normalize(label) for a in q["answers"]
                      for label in [a["name"]] + [x["text"] for x in a["aliases"]]}
                for qid, q in qs.items()}
    for row in sorted(proposals, key=lambda r: r["proposal_id"]):
        if states[row["proposal_id"]] != "verified":
            continue
        qid, eid, name = row["question_id"], row["entity_id"], row["canonical_name"]
        aid = answer_id(qid, eid)
        key = normalize(name)
        if key in occupied[qid] or aid in used_ids:
            raise ValueError(f"New membership collides with canonical name, alias or ID: {qid}/{name}")
        occupied[qid].add(key)
        used_ids.add(aid)
        # Never copy aliases from other questions. Their scope requires
        # separately reviewed assertions in a later change.
        qs[qid]["answers"].append({"id": aid, "name": name, "source_ids": [row["source_id"]], "aliases": []})
        additions[qid].append({"proposal_id": row["proposal_id"], "entity_id": eid,
                               "answer_id": aid, "canonical_name": name})

    for qid, rows in additions.items():
        q = qs[qid]
        q["expected_answers"] += len(rows)
        # One prospective version bump per touched question, regardless of
        # how many additions. No published version or history is mutated.
        q["version"] += 1
        q["answers"].sort(key=lambda a: a["id"])

    original_qs = {q["id"]: q for q in catalog["questions"]}
    orig_fps = {qid: question_fingerprint(catalog, q) for qid, q in original_qs.items()}
    changed = [{"question_id": q["id"], "baseline_version": original_qs[q["id"]]["version"],
                "candidate_version": q["version"], "baseline_fingerprint": orig_fps[q["id"]],
                "candidate_fingerprint": question_fingerprint(candidate, q),
                "added_memberships": additions[q["id"]]}
               for q in candidate["questions"] if orig_fps[q["id"]] != question_fingerprint(candidate, q)]
    if {row["question_id"] for row in changed} != set(additions):
        raise ValueError("Unexpected question changed")
    # Confirm every original answer record remains intact and staged
    # additions resolve to their intended canonical ID in both match modes.
    strict, permissive = AnswerMatcher(candidate), AnswerMatcher(candidate, allow_unreviewed_aliases=True)
    for qid, rows in additions.items():
        old = {a["id"]: a for a in original_qs[qid]["answers"]}
        new = {a["id"]: a for a in qs[qid]["answers"]}
        if any(new.get(aid) != answer for aid, answer in old.items()):
            raise ValueError("Legacy answer changed")
        for row in rows:
            for matcher in (strict, permissive):
                observation = bench.observe(matcher, qid, row["canonical_name"])
                if observation != {"stage": "exact", "answer_id": row["answer_id"], "basis": "canonical"}:
                    raise ValueError("Staged canonical answer does not resolve to its membership")

    integrity_report = integrity.guard_preview(catalog, candidate, additions)
    baseline_rows, meta = bench.load_baseline()
    comparison = bench.compare(baseline_rows, strict)
    for change in comparison["changes"]:
        if bench.accepted(change["before"]) and change["before"] != change["after"]:
            raise ValueError(f"Would alter an existing accepted input: {change['question_id']}/{change['raw']}")
        if change["expected"] and change["expected"]["rule"] in {"reject", "invalid"} and bench.accepted(change["after"]):
            raise ValueError(f"Would accept a frozen negative control: {change['question_id']}/{change['raw']}")
    counts = Counter(states.values())
    old_audit, new_audit = audit(catalog), audit(candidate)
    if new_audit["total_answers"] != old_audit["total_answers"] + counts["verified"] or (
            new_audit["total_aliases"] != old_audit["total_aliases"]):
        raise ValueError("Unexpected answer or alias inventory change")
    report = {"schema_version": "culture-membership-preview-v1", "baseline_commit": BASELINE_COMMIT,
              "production_activation": False, "candidate_identical_to_baseline": candidate == catalog,
              "ledger_sha256": digest({"proposals": proposals, "decisions": decisions}),
              "statuses": {s: counts[s] for s in ("proposed", "verified", "rejected", "excluded")},
              "preserved_legacy_memberships": len(tables["memberships"]),
              "staged_memberships": counts["verified"], "changed_questions": changed,
              "fingerprints_preserved": len(orig_fps) - len(changed),
              "benchmark_baseline_commit": meta["matcher_commit"], "benchmark": comparison,
              "integrity_guard": integrity_report,
              "review_ledger": {"proposals": proposals, "decisions": decisions}}
    return candidate, report


@contextmanager
def edit_lock(folder):
    lock = folder / ".membership-edit.lock"
    # Single local editor at a time; read, validate and replace while locked.
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise ValueError("Membership ledger is locked; inspect for an active editor before removing a stale lock") from exc
    try:
        os.close(fd)
        yield
    finally:
        lock.unlink()


def replace_table(path, columns, rows):
    # Temp file closes before replacement, including on Windows. Neither
    # partially appended CSV rows nor concurrent CLI edits are permitted.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", newline="", encoding="utf-8",
                                         dir=path.parent, delete=False) as fh:
            temporary = Path(fh.name)
            writer = csv.DictWriter(fh, fieldnames=columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def write_preview(name, candidate, report, root=pilot.ROOT):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", name):
        raise ValueError("Preview name must be a simple folder name, not a path")
    parent = root / "build" / "culture-previews"
    # Limit output to a new, isolated ignored folder, not build/catalog.json
    # or data CSVs. Refuse redirected directories as well as overwrites.
    if (root / "build").is_symlink() or parent.is_symlink():
        raise ValueError("Preview output directory is redirected")
    parent.mkdir(parents=True, exist_ok=True)
    folder = parent / name
    folder.mkdir()
    written = []
    try:
        for filename, payload in (("candidate-catalog.json", candidate), ("review-report.json", report)):
            path = folder / filename
            with path.open("x", encoding="utf-8", newline="\n") as fh:
                written.append(path)
                json.dump(payload, fh, ensure_ascii=False, indent=2)
                fh.write("\n")
    except Exception:
        for path in written:
            path.unlink()
        folder.rmdir()
        raise
    return folder


def concise(report):
    return {**{k: v for k, v in report.items() if k not in {"benchmark", "review_ledger"}},
            "benchmark_cases": report["benchmark"]["case_count"],
            "benchmark_changes": len(report["benchmark"]["changes"]),
            "benchmark_change_counts": report["benchmark"]["change_counts"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="validate the complete proposal/review ledger and preview")
    commands.add_parser("list", help="list proposals and derived statuses")
    commands.add_parser("questions", help="list Culture questions and their allowed source IDs")
    find = commands.add_parser("find", help="find existing Culture entities by preferred label or inherited spelling")
    find.add_argument("query")
    propose = commands.add_parser("propose", help="append a pending membership proposal")
    for flag in ("question-id", "entity-id", "source-id", "locator", "reason", "proposed-by"):
        propose.add_argument("--" + flag, required=True)
    propose.add_argument("--date", default=date.today().isoformat())
    review = commands.add_parser("review", help="record an explicit editorial decision")
    review.add_argument("proposal_id")
    review.add_argument("action", choices=("verified", "rejected", "excluded"))
    review.add_argument("--reviewer", required=True)
    review.add_argument("--reason", required=True)
    review.add_argument("--date", default=date.today().isoformat())
    export = commands.add_parser("preview", help="write an isolated catalog and full benchmark diff")
    export.add_argument("--name", required=True, help="new folder under build/culture-previews/")
    args = parser.parse_args()
    try:
        catalog, tables, _ = load_context()
        if args.command == "questions":
            output = [{"question_id": q["id"], "prompt": q["prompt"], "source_ids": q["source_ids"],
                       "sources": {sid: catalog["sources"][sid] for sid in q["source_ids"]}}
                      for q in culture_questions(catalog).values()]
        elif args.command == "find":
            key = normalize(args.query)
            if not key:
                raise ValueError("Enter a nonblank search")
            spellings, memberships = defaultdict(set), defaultdict(set)
            for row in tables["aliases"]:
                if key in normalize(row["text"]):
                    spellings[row["entity_id"]].add(row["text"])
            for row in tables["memberships"]:
                memberships[row["entity_id"]].add(row["question_id"])
            output = [dict(row, question_ids=sorted(memberships[row["entity_id"]]),
                           matched_spellings=sorted(spellings[row["entity_id"]]))
                      for row in tables["entities"] if key in normalize(row["preferred_label"])
                      or row["entity_id"] in spellings]
        elif args.command in {"propose", "review"}:
            with edit_lock(LEDGER):
                proposals, decisions = read_ledgers(LEDGER)
                if args.command == "propose":
                    row = new_proposal(catalog, tables, question_id=args.question_id, entity_id=args.entity_id,
                                       source_id=args.source_id, locator=args.locator, reason=args.reason,
                                       proposed_by=args.proposed_by, proposed_at=args.date)
                    proposals.append(row)
                    preview(catalog, tables, proposals, decisions)
                    replace_table(LEDGER / "membership-proposals.csv", PROPOSALS, proposals)
                    output = {**row, "status": "proposed"}
                else:
                    row = pilot.unique(proposals, "proposal_id").get(args.proposal_id)
                    if row is None:
                        raise ValueError("Unknown proposal ID")
                    decision = decision_for(row, action=args.action, reviewer=args.reviewer,
                                            reviewed_at=args.date, reason=args.reason)
                    decisions.append(decision)
                    preview(catalog, tables, proposals, decisions)
                    replace_table(LEDGER / "membership-decisions.csv", DECISIONS, decisions)
                    output = {**decision, "status": args.action, "production_activation": False}
        else:
            proposals, decisions = read_ledgers(LEDGER)
            if args.command == "list":
                states = evaluate(catalog, tables, proposals, decisions)
                output = [dict(row, status=states[row["proposal_id"]]) for row in proposals]
            else:
                candidate, report = preview(catalog, tables, proposals, decisions)
                if args.command == "preview":
                    report["output_folder"] = str(write_preview(args.name, candidate, report))
                output = concise(report)
        print(json.dumps(output, ensure_ascii=True, indent=2))
        return 0
    except (ValueError, OSError) as exc:
        print(f"Culture membership error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
