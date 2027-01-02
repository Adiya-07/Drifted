"""Evaluate frozen Global editorial fixtures without tuning or writing scores."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from engine import explore_match, global_content
from engine.catalog import normalize
from engine.practice import theme_for

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/global_content_holdout.json"


def cases(fixture=FIXTURE):
    doc = json.loads(fixture.read_text(encoding="utf-8"))
    groups = doc["groups"]
    for suffix, positives, negatives in groups:
        qid = suffix if doc.get("question_ids") == "full" else "global12-" + suffix
        for positive in positives:
            raw, expected = (positive, [positive]) if isinstance(positive, str) else positive
            yield qid, raw, expected
        for raw in negatives:
            yield qid, raw, []


def evaluate(questions, probes=None):
    """Report direct identity recognition, correct suggestions, and false accepts separately."""
    question_map = {q["id"]: q for q in questions}
    counts = defaultdict(Counter)
    question_counts = defaultdict(Counter)
    rows = []
    by_question = defaultdict(list)
    for qid, raw, expected in probes if probes is not None else cases():
        if qid not in question_map:
            raise ValueError(f"Holdout question missing: {qid}")
        by_question[qid].append((raw, expected))
    for qid, inputs in by_question.items():
        q = question_map[qid]
        matcher = explore_match.ExploreMatcher(q)
        for raw, expected in inputs:
            match = matcher.validate(qid, raw)
            names = [match["answer"]["name"]] if match["status"] == "accepted" else [a["name"] for a in match.get("candidates", [])]
            hits = set(map(normalize, expected)) & set(map(normalize, names))
            if expected:
                if match["status"] == "accepted":
                    outcome = "direct_correct" if hits else "direct_identity_review"
                elif match["status"] in {"confirm", "ambiguous"}:
                    outcome = "correct_suggestion" if hits else "other_suggestion_review"
                else:
                    outcome = "not_found"
            else:
                outcome = ("false_accept" if match["status"] == "accepted" else
                           "negative_suggestion" if match["status"] in {"confirm", "ambiguous"} else "negative_rejected")
            counts[theme_for(q)][outcome] += 1
            question_counts[qid][outcome] += 1
            rows.append({"question_id":qid,"input":raw,"expect":expected,"status":match["status"],
                         "names":names,"outcome":outcome})
    totals = Counter()
    for counter in counts.values():
        totals.update(counter)
    def metrics(counter):
        positives = sum(counter[k] for k in ("direct_correct","direct_identity_review","correct_suggestion","other_suggestion_review","not_found"))
        negatives = sum(counter[k] for k in ("false_accept","negative_suggestion","negative_rejected"))
        return {"positive":positives,"negative":negatives,
                "direct_correct":counter["direct_correct"],"correct_suggestions":counter["correct_suggestion"],
                "recognition_pct":round(100*(counter["direct_correct"]+counter["correct_suggestion"])/positives,2) if positives else None,
                "negative_not_directly_accepted_pct":round(100*(negatives-counter["false_accept"])/negatives,2) if negatives else None,
                "outcomes":dict(counter)}
    return {"scope":"editorial holdout, not independently human-reviewed", "questions":len(by_question),
            "totals":metrics(totals), "themes":{k:metrics(v) for k,v in sorted(counts.items())},
            "per_question":{k:metrics(v) for k,v in sorted(question_counts.items())},
            "cases":rows}


def packed_questions():
    """Use the runtime overlay conversion, independent of the legacy catalog."""
    catalog = {"questions":[], "sources":{}, "snapshot_date":"2026-12-31"}
    global_content.extend(catalog,{})
    return catalog["questions"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,help="Write the case-level report to a local file")
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--fresh",action="store_true",help="Evaluate the first post-repair diagnostic (now regression)")
    group.add_argument("--phase13",action="store_true",help="Evaluate Phase 13 repaired diagnostic")
    group.add_argument("--phase13-fresh",action="store_true",help="Evaluate the original Phase 13 fresh diagnostic (now a repair regression)")
    group.add_argument("--phase13b-holdout",action="store_true",help="Evaluate the frozen Phase 13B pre-repair editorial holdout")
    group.add_argument("--phase13c-holdout",action="store_true",help="Evaluate the frozen Phase 13C pre-repair editorial holdout")
    group.add_argument("--phase13d-holdout",action="store_true",help="Evaluate the frozen Phase 13D full-runtime editorial holdout")
    group.add_argument("--phase13e-transfer",action="store_true",help="Evaluate the targeted expansion fixture")
    group.add_argument("--everyday-descriptions", action="store_true",
                       help="Check the Phase 14C descriptive guesses and identity regression")
    parser.add_argument("--beta-data",type=Path,help="Use the actual Global Explore catalog, not the packed candidate view")
    args = parser.parse_args()
    fixture = FIXTURE.with_name("global_content_fresh.json") if args.fresh else FIXTURE
    if args.phase13:fixture=FIXTURE.with_name("global_phase13_diagnostic.json")
    if args.phase13_fresh:fixture=FIXTURE.with_name("global_phase13_fresh.json")
    if args.phase13b_holdout:fixture=FIXTURE.with_name("global_phase13b_holdout.json")
    if args.phase13c_holdout:fixture=FIXTURE.with_name("global_phase13c_holdout.json")
    if args.phase13d_holdout:
        fixture=FIXTURE.with_name("global_phase13d_holdout.json")
        if not args.beta_data:parser.error("--phase13d-holdout requires --beta-data")
    if args.phase13e_transfer:
        fixture=FIXTURE.with_name("global_phase13e_transfer.json")
        if not args.beta_data:parser.error("--phase13e-transfer requires --beta-data")
    if args.everyday_descriptions:
        fixture = FIXTURE.with_name("everyday_descriptions.json")
    probes=list(cases(fixture))
    if args.beta_data:
        from tools.global_audit import runtime_catalog
        from tools.global_playtest import selected_questions
        catalog,mapping=runtime_catalog(args.beta_data)
        questions=list(selected_questions(catalog,mapping).values())
        available={q["id"] for q in questions}
        inactive=sorted({qid for qid,_,_ in probes if qid not in available})
        if (args.phase13c_holdout or args.phase13d_holdout or args.phase13e_transfer or args.everyday_descriptions) and inactive:
            raise ValueError(f"Frozen holdout prompts no longer active: {inactive}")
        report=evaluate(questions,[probe for probe in probes if probe[0] in available])
        report["excluded_inactive_questions"]=inactive
    elif args.everyday_descriptions:
        from engine import everyday
        questions = [everyday.compile_question(key, row, "2027-01-02")
                     for key, row in everyday.banks().items()]
        report = evaluate(questions, probes)
    else:
        report=evaluate(packed_questions(),probes)
        report["catalog_scope"]="packed candidate view; not all prompts are active in the 600-question pool"
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="cases"},indent=2))
    if report["totals"]["outcomes"].get("false_accept"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
