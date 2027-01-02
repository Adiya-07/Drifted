"""Evaluate a prompt-only recall study or the developer regression suite."""
import argparse
from collections import Counter, defaultdict
import csv
from pathlib import Path
import json

from engine import casual_global, explore_review, pools
from engine.catalog import normalize
from engine.explore_match import ExploreMatcher
from engine.explore_challenges import SCENARIOS
from tools.global_audit import runtime_catalog

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "tests/fixtures/phase15.tsv"
FIELDS = ("question", "kind", "guess", "expected")
KINDS = {"obvious", "valid", "invalid"}


def inventory(catalog, mapping):
    questions = {}
    for pool in pools.MODES:
        rows = pools.select(catalog["questions"], pool, mapping)
        if pool == "global":
            rows = list(casual_global.playable(rows, mapping))
        if any(q["id"] == "bulk-music-genres" for q in rows):
            rows = [q for q in rows if q["id"] != "p4-music-genres"]
        for q in explore_review.active(rows):
            questions[q["id"]] = q
    return questions


def read_cases(path, scope):
    groups = defaultdict(list)
    seen = set()
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        if reader.fieldnames != list(FIELDS):
            raise ValueError(f"Expected TSV columns {FIELDS}")
        for line, row in enumerate(reader, 2):
            if None in row or None in row.values():
                raise ValueError(f"Bad columns on line {line}")
            qid, kind, guess, expected = (row[k].strip() for k in FIELDS)
            key = (qid, normalize(guess))
            if (qid not in scope or kind not in KINDS or not key[1] or len(guess) > 120
                    or bool(expected) != (kind != "invalid") or key in seen):
                raise ValueError(f"Invalid or duplicate probe on line {line}: {qid} {guess}")
            seen.add(key)
            groups[qid].append((kind, guess, expected))
    return groups


def evaluate(questions, groups):
    totals = Counter()
    misses = []
    incomplete = []
    for key, q in questions.items():
        probes = groups.get(key, [])
        if {p[0] for p in probes} != KINDS:
            incomplete.append(key)
        if not probes:
            continue
        matcher = ExploreMatcher(q)
        for kind, guess, expected in probes:
            result = matcher.validate(key, guess)
            accepted = result["status"] == "accepted"
            name = result.get("answer", {}).get("name")
            suggested = [a["name"] for a in result.get("candidates", [])]
            if kind == "invalid":
                totals["invalid"] += 1
                totals["rejected"] += not accepted
                totals["invalid_suggestions"] += bool(suggested)
                passed = not accepted
            else:
                totals["positive"] += 1
                passed = accepted and normalize(name) == normalize(expected)
                totals["direct"] += passed
                totals["wrong_identity"] += accepted and not passed
                totals["correct_suggestions"] += normalize(expected) in set(map(normalize, suggested))
                if kind == "obvious":
                    totals["obvious"] += 1
                    totals["obvious_direct"] += passed
            if not passed:
                misses.append(dict(question=key, guess=guess, expected=expected, actual=name,
                                   status=result["status"], suggestions=suggested))
    reached = bool(questions) and not incomplete and (
        totals["direct"] * 100 >= 95 * totals["positive"]
        and totals["obvious_direct"] == totals["obvious"]
        and totals["rejected"] * 100 >= 99 * totals["invalid"])
    return dict(questions=len(questions), incomplete=incomplete, totals=dict(totals),
                numeric_targets_met=reached, misses=misses)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--beta-data", type=Path, default=ROOT / "build/beta/data")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--diagnostic", action="store_true",
                        help="Run the separate targeted comparison, including paused prompts")
    source.add_argument("--followup", action="store_true", help="Phase 18 follow-up, excluded from repairs")
    source.add_argument("--stress", action="store_true", help="Frozen Phase 18 editorial stress sample")
    source.add_argument("--transfer", action="store_true",
                        help="Run Phase 15B probes on current and paused prompts")
    source.add_argument("--cases", type=Path, help="Separately authored TSV, covering all active prompts")
    parser.add_argument("--prompts", type=Path, help="Export only prompts to a new TSV and exit")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    catalog, mapping = runtime_catalog(args.beta_data)
    active = inventory(catalog, mapping)
    if args.prompts:
        with args.prompts.open("x", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, delimiter="\t")
            writer.writerow(["question", "prompt"])
            for key, q in sorted(active.items()):
                writer.writerow([key, q.get("practice_prompt") or SCENARIOS.get(key, q["prompt"])])
        return
    paused = {q["id"]: q for q in catalog["questions"] if q["id"] in explore_review.PAUSED}
    sample = next((name for enabled, name in (
        (args.diagnostic, "phase15_diagnostic.tsv"), (args.transfer, "phase15b_transfer.tsv"),
        (args.stress, "phase18.tsv"), (args.followup, "phase18_followup.tsv")) if enabled), None)
    if sample:
        scope = active | paused
        groups = read_cases(DEFAULT.with_name(sample), scope)
        result = evaluate({k: scope[k] for k in groups}, groups)
        # A targeted sample cannot certify the full menu.
        result.pop("numeric_targets_met")
        result.pop("incomplete")
        report = {"source": "developer diagnostic, no release gate", "fixture": sample, "sample": result}
    else:
        groups = read_cases(args.cases or DEFAULT, active if args.cases else active | paused)
        report = {"source": "external, independence unverified" if args.cases else "developer regression",
                  "active": evaluate(active, groups)}
        if not args.cases:
            report["paused"] = evaluate(paused, groups)
    if args.out:
        args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if not sample and not report["active"]["numeric_targets_met"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
