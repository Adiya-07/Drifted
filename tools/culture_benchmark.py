"""Phase 8.1: frozen strict-matcher behaviour; separate editorial expectations.

Run from repo root: python -m tools.culture_benchmark check
No player databases are read. Freeze is explicit and refuses to overwrite.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from engine.catalog import build_catalog
from engine.match import AnswerMatcher
from tools.culture_playtest import culture_questions

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "culture"
DATA = ROOT / "data"
GOLDEN = tuple(FIXTURES / f"golden-{i:02}.jsonl" for i in range(1, 5))
META = FIXTURES / "baseline.json"
PROBE_FILES = ("phase78-culture-probes.txt", "phase78-culture-fresh-probes.txt")
ASI_FILE = "phase78-culture-asi-holdout.txt"


def json_line(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def lines(path):
    return (line for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#"))


def read_jsonl(path):
    return [json.loads(line) for line in lines(path)]


def observe(matcher, qid, raw):
    """Capture user-visible match stage, exact identity and ordered suggestions.
    Do not lock incidental similarity floats or display messages.
    """
    result = matcher.validate(qid, raw)
    status = result["status"]
    if status == "accepted":
        basis = result["answer"]["match_basis"]
        return {"stage": "exact" if basis == "canonical" else "alias",
                "answer_id": result["answer"]["id"], "basis": basis}
    return {"stage": status, "candidate_ids": [a["id"] for a in result.get("candidates", [])]}


def accepted(observation):
    return observation["stage"] in {"exact", "alias"}


def expectation_met(expected, actual):
    if expected is None:
        return None
    rule = expected["rule"]
    if rule == "reject":
        # Suggestions do not grant points. Count wrong suggestions separately.
        return not accepted(actual)
    if rule == "invalid":
        return actual["stage"] == "invalid_input"
    if rule not in {"accept", "accept_or_suggest"}:
        raise ValueError(f"Unknown expectation: {rule}")
    aid = expected.get("answer_id")
    # A valid but missing entity has no legacy ID yet. Never credit an
    # unrelated acceptance; after adding it, adjudicate its new ID explicitly.
    if not aid:
        return False
    if accepted(actual):
        return actual["answer_id"] == aid
    return (rule == "accept_or_suggest" and actual["stage"] in {"confirm", "ambiguous"}
            and aid in actual["candidate_ids"])


def inputs_for(catalog):
    qs = culture_questions(catalog)
    cases = {}

    def add(qid, raw, origin, expected=None):
        if qid not in qs:
            raise ValueError(f"Unknown culture question {qid}")
        row = cases.setdefault((qid, raw), {"question_id": qid, "raw": raw,
                                            "origins": [], "expected": None})
        if origin not in row["origins"]:
            row["origins"].append(origin)
        if expected is not None:
            if row["expected"] is not None and row["expected"] != expected:
                raise ValueError(f"Conflicting labels: {qid}/{raw}")
            row["expected"] = expected

    # Keep every exact input spelling, even pending or colliding aliases.
    # Deduplicate only identical (question ID, raw string), retaining origins.
    for qid, q in qs.items():
        for a in q["answers"]:
            add(qid, a["name"], ["canonical", a["id"]])
            for alias in a["aliases"]:
                add(qid, alias["text"], ["alias", a["id"], alias["basis"]])
    # Prior probes are diagnostic claims, not independent validated truth.
    for filename in PROBE_FILES:
        for line in lines(DATA / "candidates" / filename):
            qid, positives, negatives = line.split("|")
            for token in filter(None, positives.split(";")):
                raw, _, target = token.partition("=")
                add(qid, raw, ["diagnostic_positive", filename, target or raw])
            for raw in filter(None, negatives.split(";")):
                add(qid, raw, ["diagnostic_negative", filename])
    for line in lines(DATA / "candidates" / ASI_FILE):
        qid, raw, locator = line.split("|")
        add(qid, raw, ["asi_candidate", ASI_FILE, locator])
    # Genuine labels are editorial controls, previously known regression
    # identities and one verified missing ASI record. They are not held-out.
    def label(qid, raw, rule, source, canonical=None):
        expected = {"rule": rule, "source": source}
        if canonical is not None:
            matches = [a["id"] for a in qs[qid]["answers"] if a["name"] == canonical]
            if len(matches) != 1 and (qid, raw) != ("culture-mosques", "Kabuli Bagh Mosque Panipat"):
                raise ValueError(f"Unresolved editorial target {qid}/{canonical}")
            expected.update(canonical=canonical, answer_id=matches[0] if matches else None)
        add(qid, raw, ["editorial_label"], expected)

    for line in lines(FIXTURES / "controls.txt"):
        qid, good, bad = line.split("|")
        label(qid, good, "accept", "Phase 8.1 editorial scope control", good)
        label(qid, bad, "reject", "Phase 8.1 editorial scope control")
        for raw, rule in (("x", "reject"), ("zzqvxj", "reject"), ("!", "invalid")):
            label(qid, raw, rule, "Phase 8.1 input boundary control")
    for qid, raw in (("religion-tamil-temples", "temple"), ("p42-south-forts", "fort"),
                     ("culture-mosques", "mosque"), ("culture-indian-palaces", "palace")):
        label(qid, raw, "reject", "Generic category name, not a named entity")
    for row in read_jsonl(FIXTURES / "labelled.jsonl"):
        label(row["question_id"], row["raw"], row["rule"], row["source"], row.get("canonical"))
    return [cases[k] for k in sorted(cases)]


def freeze(catalog, commit, output=GOLDEN, meta=META):
    if any(path.exists() for path in output) or meta.exists():
        raise ValueError("Frozen baseline already exists; do not overwrite it.")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Provide the verified full baseline commit SHA.")
    rows = inputs_for(catalog)
    matcher = AnswerMatcher(catalog)
    for row in rows:
        row["observed"] = observe(matcher, row["question_id"], row["raw"])
        row["known_wrong"] = expectation_met(row["expected"], row["observed"]) is False
    blob = ("\n".join(map(json_line, rows)) + "\n").encode("utf-8")
    qs = culture_questions(catalog)
    metadata = {"schema_version": 1, "matcher_commit": commit, "mode": "strict",
                "question_count": len(qs), "case_count": len(rows),
                "canonical_entries": sum(len(q["answers"]) for q in qs.values()),
                "alias_entries": sum(len(a["aliases"]) for q in qs.values() for a in q["answers"]),
                "sha256": hashlib.sha256(blob).hexdigest(), "player_log_rows": 0,
                "shards": [path.name for path in output]}
    for i, path in enumerate(output):
        with path.open("xb") as f:
            f.write(("".join(json_line(row) + "\n" for row in rows[i*len(rows)//len(output):(i+1)*len(rows)//len(output)])).encode("utf-8"))
    with meta.open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(metadata, indent=2, sort_keys=True) + "\n")
    return metadata


def load_baseline(paths=GOLDEN, meta=META):
    metadata = json.loads(meta.read_text(encoding="utf-8"))
    if metadata["schema_version"] != 1 or metadata["mode"] != "strict":
        raise ValueError("Unsupported benchmark")
    if [path.name for path in paths] != metadata["shards"]:
        raise ValueError("Frozen fixture shard list mismatch")
    # Normalize only platform line endings (Windows checkout uses CRLF).
    blob = "".join(path.read_text(encoding="utf-8") for path in paths).encode("utf-8")
    if hashlib.sha256(blob).hexdigest() != metadata["sha256"]:
        raise ValueError("Frozen fixture checksum mismatch")
    rows = [row for path in paths for row in read_jsonl(path)]
    if len(rows) != metadata["case_count"] or len({(r["question_id"], r["raw"]) for r in rows}) != len(rows):
        raise ValueError("Invalid fixture cardinality")
    return rows, metadata


def change_type(before, after):
    if not accepted(before) and accepted(after):
        return "newly_accepted"
    if accepted(before) and not accepted(after):
        return "newly_rejected"
    if accepted(before) and accepted(after) and before["answer_id"] != after["answer_id"]:
        return "changed_identity"
    if before.get("candidate_ids") != after.get("candidate_ids"):
        return "changed_suggestions"
    return "changed_stage_or_basis"


def compare(rows, matcher):
    changes = []
    groups = Counter()
    stages = Counter()
    quality = Counter()
    known_gaps = []
    for row in rows:
        qid, raw, before = row["question_id"], row["raw"], row["observed"]
        actual = observe(matcher, qid, raw) if qid in matcher.questions else {"stage": "missing_question"}
        stages[actual["stage"]] += 1
        if actual != before:
            kind = change_type(before, actual)
            groups[kind] += 1
            changes.append({"type": kind, "question_id": qid, "raw": raw,
                            "before": before, "after": actual, "expected": row["expected"]})
        expected = row["expected"]
        if expected is not None:
            quality["labelled"] += 1
            met = expectation_met(expected, actual)
            quality["expectations_met" if met else "expectations_unmet"] += 1
            if expected["rule"] in {"accept", "accept_or_suggest"}:
                quality["positive"] += 1
                if met:
                    quality["positive_direct" if accepted(actual) else "positive_suggested"] += 1
                else:
                    quality["positive_unresolved_or_wrong"] += 1
            else:
                quality["negative_or_invalid"] += 1
                if accepted(actual):
                    quality["false_accept"] += 1
                elif actual.get("candidate_ids"):
                    quality["negative_suggestion"] += 1
            if not met:
                known_gaps.append({"question_id": qid, "raw": raw, "expected": expected,
                                   "actual": actual, "baseline_known_wrong": row["known_wrong"]})
    return {"case_count": len(rows), "stages": dict(stages), "labelled_controls": dict(quality),
            "change_counts": dict(groups), "changes": changes, "unmet_expectations": known_gaps}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    freeze_parser = sub.add_parser("freeze", help="create the original golden file once")
    freeze_parser.add_argument("--commit", required=True)
    check = sub.add_parser("check", help="compare against immutable baseline; exit 1 on differences")
    check.add_argument("--report", type=Path, help="optional full JSON diff written locally")
    args = parser.parse_args()
    catalog = build_catalog(DATA)
    if args.command == "freeze":
        print(json.dumps(freeze(catalog, args.commit), indent=2))
        return 0
    rows, meta = load_baseline()
    report = compare(rows, AnswerMatcher(catalog))
    report["baseline_commit"] = meta["matcher_commit"]
    if args.report:
        args.report.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "changes"}, indent=2, ensure_ascii=True))
    for change in report["changes"][:10]:
        print(json_line(change).encode("ascii", "backslashreplace").decode("ascii"))
    return int(bool(report["changes"]))


if __name__ == "__main__":
    raise SystemExit(main())
