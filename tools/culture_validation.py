"""Phase 8.5: offline Culture migration and quality decision; never activates gameplay."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import tempfile

from engine import archive, daily
from engine.catalog import build_catalog, normalize, question_fingerprint
from engine.match import AnswerMatcher
from tools import archive_audit, culture_benchmark as bench, culture_entities as pilot
from tools import culture_integrity as integrity, culture_memberships as memberships
from tools.culture_playtest import culture_questions

FIXTURES = bench.ROOT / "tests" / "fixtures" / "culture-validation"
INPUTS = ("editorial.txt", "asi.txt", "regional.txt")
RELEASE_BASE = "85c5010d2bf928c13c5d657a28190db2defdb6ce"
# A finite inventory named explicitly by the question definition.
FINITE = {"culture-classical-dance": 8, "religion-vishnu-avatars": 11}
LIMITS = {"overall_recognition": 95, "per_question_recognition": 90,
          "negative_rejection": 99, "obvious_recognition": 100,
          "distinct_positive_inputs_per_question": 20, "negatives_per_question": 10}


def lines(path):
    return (line for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#"))


def digest(value):
    return hashlib.sha256(bench.json_line(value).encode("utf-8")).hexdigest()


def parse_positive(token):
    raw, sep, names = token.partition("=>")
    return raw, names.split("~") if sep else [raw]


def load_inputs(qids, folder=FIXTURES):
    meta = json.loads((folder / "inputs.json").read_text(encoding="utf-8"))
    if (meta.get("schema_version") != "culture-validation-input-v1"
            or meta.get("selected_against") != RELEASE_BASE
            or meta.get("human_reviewed") is not False
            or set(meta.get("input_files", {})) != set(INPUTS)):
        raise ValueError("Invalid frozen validation input metadata")
    for name in INPUTS:
        actual = hashlib.sha256((folder / name).read_text(encoding="utf-8").encode()).hexdigest()
        if actual != meta["input_files"][name]:
            raise ValueError("Frozen validation input changed: " + name)
    cases = []
    primary = set()

    def add(qid, raw, names, group, locator, *, obvious=False):
        if (qid not in qids or not normalize(raw) or len(raw) > 120
                or raw != raw.strip() or any(not n or not normalize(n) for n in names)):
            raise ValueError(f"Invalid case {qid}/{raw}")
        case = {"question_id": qid, "raw": raw, "expected_names": names,
                "group": group, "locator": locator, "obvious": obvious}
        case["case_id"] = digest([group, qid, raw])[:24]
        cases.append(case)

    for line in lines(folder / "editorial.txt"):
        qid, positive, negative = line.split("|")
        if qid in primary:
            raise ValueError("Repeated primary question")
        primary.add(qid)
        target_keys = set()
        for i, token in enumerate(positive.split(";")):
            raw, names = parse_positive(token)
            keys = {normalize(n) for n in names}
            if target_keys & keys:
                raise ValueError("Repeated intended entity: " + qid + "/" + raw)
            target_keys.update(keys)
            add(qid, raw, names, "editorial_positive", "prompt-first editorial; factual review pending", obvious=i == 0)
        for raw in negative.split(";"):
            add(qid, raw, [], "editorial_negative", "prompt-first scope distractor; review pending")
    if primary != set(qids):
        raise ValueError("Editorial sample must cover all Culture questions")
    for line in lines(folder / "asi.txt"):
        qid, names, locator = line.split("|")
        names = names.split("~")
        page, number = locator.split(":")
        if not (page.isdigit() and number.isdigit()):
            raise ValueError("ASI locator must be page:item")
        add(qid, names[0], names, "asi_candidate", "ASI January 2024 PDF " + locator)
    for line in lines(folder / "regional.txt"):
        qid, raw, names, note = line.split("|")
        add(qid, raw, names.split("~"), "regional", note)
    seen = set()
    for case in cases:
        key = (case["question_id"], normalize(case["raw"]))
        # All groups kept disjoint to prevent repeated inputs inflating metrics.
        if key in seen:
            raise ValueError("Duplicate normalized input: " + case["question_id"] + "/" + case["raw"])
        seen.add(key)
    return cases, meta


def classify(case, result):
    """Explicitly distinguish identity-confirmed, unresolved, and no recognition.

    Only the pre-authored expected display names (normalized) establish
    identity here. Using the answer catalog's own aliases as ground truth
    would let an incorrect mapping validate itself. A different display
    name could still be an equivalent identity and requires adjudication.
    """
    names = {normalize(n) for n in case["expected_names"]}
    status = result["status"]
    offered = result.get("candidates", [])
    if not names:
        if status == "accepted":
            return "negative_accepted"
        return "negative_suggestion" if offered else "negative_rejected"
    if status == "accepted":
        return ("positive_direct_identity" if normalize(result["answer"]["name"]) in names
                else "positive_direct_identity_review")
    if offered:
        return ("positive_correct_suggestion" if any(normalize(a["name"]) in names for a in offered)
                else "positive_suggestion_identity_review")
    return "positive_not_found" if status == "not_found" else "positive_invalid"


def observation(matcher, case):
    result = matcher.validate(case["question_id"], case["raw"])
    short = {"status": result["status"]}
    if "answer" in result:
        short["answer"] = {k: result["answer"][k] for k in ("id", "name", "match_basis")}
    if "candidates" in result:
        short["candidates"] = [{k: a[k] for k in ("id", "name")} for a in result["candidates"]]
    return {"classification": classify(case, result), **short}


def percentage(n, d):
    return round(100 * n / d, 2) if d else None


def metrics(rows, side="candidate"):
    tally = Counter(row[side]["classification"] for row in rows)
    positive = sum(n for label, n in tally.items() if label.startswith("positive_"))
    negative = sum(n for label, n in tally.items() if label.startswith("negative_"))
    direct = tally["positive_direct_identity"]
    suggested = tally["positive_correct_suggestion"]
    uncertain = tally["positive_direct_identity_review"] + tally["positive_suggestion_identity_review"]
    rejected = tally["negative_rejected"] + tally["negative_suggestion"]
    return {"cases": len(rows), "positive_cases": positive, "negative_cases": negative,
            "classification_counts": dict(sorted(tally.items())),
            "direct_identity_count": direct, "correct_suggestion_count": suggested,
            "identity_review_count": uncertain, "recognition_count": direct + suggested,
            "recognition_pct": percentage(direct + suggested, positive),
            # Optimistic sensitivity analysis: every unadjudicated result
            # is assumed correct. Not a verified recognition rate.
            "optimistic_recognition_pct": percentage(direct + suggested + uncertain, positive),
            "not_found_count": tally["positive_not_found"],
            "raw_direct_accept_pct": percentage(direct + tally["positive_direct_identity_review"], positive),
            "negative_rejection_pct": percentage(rejected, negative),
            "negative_direct_accept_count": tally["negative_accepted"],
            "negative_suggestion_count": tally["negative_suggestion"]}


def evaluate(cases, old, new, frozen):
    before, after = AnswerMatcher(old), AnswerMatcher(new)
    previous = {(r["question_id"], normalize(r["raw"])) for r in frozen}
    rows = []
    for case in cases:
        a, b = observation(before, case), observation(after, case)
        rows.append({**case, "previous_normalized_input": (case["question_id"], normalize(case["raw"])) in previous,
                     "legacy": a, "candidate": b})
    groups = {group: [r for r in rows if r["group"] == group]
              for group in ("editorial_positive", "editorial_negative", "asi_candidate", "regional")}
    editorial = groups["editorial_positive"] + groups["editorial_negative"]
    per_question = {qid: metrics([r for r in editorial if r["question_id"] == qid])
                    for qid in sorted({r["question_id"] for r in editorial})}
    changes = [{"case_id": r["case_id"], "question_id": r["question_id"], "raw": r["raw"],
                "legacy": r["legacy"], "candidate": r["candidate"]}
               for r in rows if r["legacy"] != r["candidate"]]
    novel = [r for r in rows if not r["previous_normalized_input"]]
    # Independent-from-existing-input results have a distinct denominator.
    # The editorial set includes known common names by design and is neither
    # blinded human evidence nor representative of real players.
    result = {"groups": {k: metrics(v) for k, v in groups.items()},
              "editorial": metrics(editorial), "obvious": metrics([r for r in editorial if r["obvious"]]),
              "novel_normalized_inputs": metrics(novel),
              "novel_by_group": {k: metrics([r for r in v if not r["previous_normalized_input"]])
                                 for k, v in groups.items()},
              "previous_normalized_inputs": len(rows) - len(novel),
              "per_question": per_question, "comparison_cases": len(rows),
              "legacy_metrics": metrics(rows, "legacy"), "candidate_metrics": metrics(rows),
              "changes": changes, "case_report_sha256": digest(rows)}
    return result, rows


def review_queue(rows):
    """Prioritized offline worklist, never a reviewed answer admission."""
    buckets = defaultdict(list)
    for row in rows:
        outcome = row["candidate"]["classification"]
        if outcome in {"positive_direct_identity", "positive_correct_suggestion", "negative_rejected"}:
            continue
        # Incorrect accepts are safety-critical; then unknowns, offers
        # requiring identity adjudication, and non-scoring negative offers.
        rank = (0 if outcome == "negative_accepted" else
                1 if outcome in {"positive_not_found", "positive_invalid"} else 2)
        buckets[row["question_id"]].append({
            "priority": rank, "case_id": row["case_id"], "raw": row["raw"],
            "group": row["group"], "locator": row["locator"],
            "expected_names": row["expected_names"], "observed": row["candidate"],
            "review_status": "unreviewed", "previous_normalized_input": row["previous_normalized_input"]})
    return [{"question_id": qid,
             "not_found_or_invalid": sum(r["priority"] == 1 for r in bucket),
             "identity_or_negative_suggestion_review": sum(r["priority"] == 2 for r in bucket),
             "negative_auto_accepts": sum(r["priority"] == 0 for r in bucket),
             "cases": sorted(bucket, key=lambda r: (r["priority"], r["case_id"]))}
            for qid, bucket in sorted(buckets.items(),
                key=lambda item: (-sum(r["priority"] == 0 for r in item[1]),
                                  -sum(r["priority"] == 1 for r in item[1]), item[0]))]


def compare_archive(old, candidate):
    """Actual old-to-candidate replay, synthetic DB only, never a real player DB."""
    starting = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)
    later = starting + timedelta(days=5)
    questions = culture_questions(old)
    ids = list(questions)
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "game.sqlite3"
        checks = []
        for n in range(0, len(ids), 10):
            day = starting + timedelta(days=n // 10)
            chosen = ids[n:n+10]
            challenge = daily.publish(db, old, question_ids=chosen, now=day)
            daily.start(db, old, "synthetic-archive-auditor", now=day)
            raw = questions[chosen[0]]["answers"][0]["name"]
            receipt = daily.answer(db, challenge["challenge_id"], "synthetic-archive-auditor", 1, raw, now=day)
            if receipt["submission_status"] != "accepted":
                raise ValueError("Synthetic publication receipt changed")
            replay = archive.start(db, old, challenge["date"], now=later)
            # Every Culture prompt has a replay comparison, not just first slot.
            for position, qid in enumerate(chosen, 1):
                entry = questions[qid]["answers"][0]["name"]
                before = archive.check(db, challenge["date"], replay["challenge_id"], position, entry, now=later)
                if before["match"]["status"] != "accepted" or before["match"]["answer"]["id"] != questions[qid]["answers"][0]["id"]:
                    raise ValueError("Synthetic replay did not accept the intended canonical")
                checks.append((challenge["date"], replay["challenge_id"], position, entry, before))
        baseline = archive_audit.audit(db)
        expected = json.loads((bench.FIXTURES / "archive-synthetic.json").read_text(encoding="utf-8"))
        if baseline != expected or baseline["receipt_errors"]:
            raise ValueError("Frozen synthetic archive audit changed")
        for day, challenge_id, position, raw, before in checks:
            replay = archive.start(db, candidate, day, now=later)
            if replay["challenge_id"] != challenge_id:
                raise ValueError("Archive challenge identity changed")
            after = archive.check(db, day, challenge_id, position, raw, now=later)
            if after != before:
                raise ValueError("Archive replay receipt changed")
        if archive_audit.audit(db) != baseline:
            raise ValueError("Archive stored reward map changed")
    return {"synthetic_challenges": baseline["published_challenges"],
            "canonical_reward_records": sum(d["canonical_rewards"] for d in baseline["days"]),
            "stored_pick_receipts": sum(d["picks_checked"] for d in baseline["days"]),
            "replay_checks": len(checks), "score_maps_identical": True,
            "audit_sha256": digest(baseline), "real_player_db_used": False}


def gate(report):
    reasons = []
    stats = report["diagnostics"]
    overall = stats["editorial"]
    def meets(n, d, target):
        return bool(d) and n * 100 >= d * target
    if not meets(overall["recognition_count"], overall["positive_cases"], LIMITS["overall_recognition"]):
        reasons.append("editorial_recognition_below_95_percent")
    if not meets(overall["negative_cases"] - overall["negative_direct_accept_count"],
                 overall["negative_cases"], LIMITS["negative_rejection"]):
        reasons.append("editorial_negative_rejection_below_99_percent")
    obvious = stats["obvious"]
    if not meets(obvious["recognition_count"], obvious["positive_cases"], LIMITS["obvious_recognition"]):
        reasons.append("editorial_obvious_controls_incomplete")
    below = [qid for qid, s in stats["per_question"].items()
             if not meets(s["recognition_count"], s["positive_cases"], LIMITS["per_question_recognition"])]
    undersampled = [qid for qid, s in stats["per_question"].items()
                    if s["positive_cases"] < FINITE.get(qid, LIMITS["distinct_positive_inputs_per_question"])
                    or s["negative_cases"] < LIMITS["negatives_per_question"]]
    if below:
        reasons.append("questions_below_90_percent")
    if undersampled:
        reasons.append("question_sample_floor_not_met")
    if stats["changes"] or report["frozen_changes"]:
        reasons.append("unexplained_matcher_changes")
    if report["known_regression_gaps"]:
        reasons.append("known_frozen_regression_gaps")
    if not report["archive"]["score_maps_identical"]:
        reasons.append("archive_invariance_failed")
    # These cannot be asserted by this automated study. Separate future,
    # reviewed evidence is required before any live loader switch.
    reasons += ["independent_human_label_review_missing",
                "real_player_coverage_and_rarity_calibration_missing"]
    if report["source_licences_requiring_review"]:
        reasons.append("source_licence_review_incomplete")
    return {"decision": "NO_GO" if reasons else "GO", "reasons": reasons,
            "below_per_question_target": below, "under_sample_floor": undersampled,
            "production_activation": False}


def run():
    old = build_catalog(pilot.DATA)
    qs = culture_questions(old)
    cases, meta = load_inputs(qs)
    frozen, baseline = bench.load_baseline()
    shadow, tables, structural = memberships.load_context()
    proposals, decisions = memberships.read_ledgers()
    candidate, preview = memberships.preview(shadow, tables, proposals, decisions)
    diagnostics, rows = evaluate(cases, old, candidate, frozen)
    frozen_report = bench.compare(frozen, AnswerMatcher(candidate))
    source_status = integrity.provenance(old, tables)["counts"]
    candidate_questions = {q["id"]: q for q in candidate["questions"]}
    queue = review_queue(rows)
    report = {"schema_version": "culture-validation-v1", "baseline_commit": RELEASE_BASE,
              "input_manifest_sha256": digest(meta), "limits": LIMITS,
              "human_reviewed": False, "question_count": len(qs),
              "candidate_identical": old == candidate, "legacy_memberships": structural["legacy_memberships"],
              "staged_memberships": preview["staged_memberships"],
              "fingerprints_preserved": sum(question_fingerprint(old, q) ==
                  question_fingerprint(candidate, candidate_questions[q["id"]])
                  for q in old["questions"] if q["id"] in candidate_questions),
              "frozen_cases": baseline["case_count"], "frozen_changes": frozen_report["changes"],
              "known_regression_gaps": frozen_report["unmet_expectations"],
              "source_licences_requiring_review": source_status["source_licence_review"],
              "diagnostics": diagnostics, "archive": compare_archive(old, candidate),
              "review_queue": {"questions": len(queue), "cases": sum(len(q["cases"]) for q in queue),
                               "sha256": digest(queue)}}
    report["release_gate"] = gate(report)
    return report, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "release-gate"))
    parser.add_argument("--report", help="new local report name (no overwrite)")
    args = parser.parse_args()
    report, rows = run()
    if args.report:
        if not args.report.isascii() or not args.report.replace("-", "").replace("_", "").isalnum():
            parser.error("Report name must contain only ASCII letters, digits, hyphens or underscores")
        folder = bench.ROOT / "build" / "culture-validation"
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / (args.report + ".json")).open("x", encoding="utf-8") as out:
            json.dump({"summary": report, "cases": rows, "review_queue": review_queue(rows)}, out, indent=2, ensure_ascii=True)
            out.write("\n")
    # CI checks the frozen measured result, not a dishonest always-passing launch gate.
    expected = json.loads((FIXTURES / "observed.json").read_text(encoding="utf-8"))
    if report != expected:
        raise SystemExit("Validation snapshot changed; inspect a fresh report and explain every difference.")
    concise = dict(report)
    concise["diagnostics"] = {k: v for k, v in report["diagnostics"].items() if k != "per_question"}
    print(json.dumps(concise, indent=2, ensure_ascii=True))
    return int(args.command == "release-gate" and report["release_gate"]["decision"] != "GO")


if __name__ == "__main__":
    raise SystemExit(main())
