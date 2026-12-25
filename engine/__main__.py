"""Catalog CLI; only optional live candidate discovery uses the network."""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

from .catalog import audit, build_catalog
from .match import AnswerMatcher


def main() -> None:
    # JSON and native-script output always use UTF-8, including when stdout is
    # redirected to a subprocess pipe on a legacy Windows ANSI code page.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="strict")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser(description="South Indian trivia dataset builder")
    parser.add_argument("--data", type=Path, default=Path(__file__).resolve().parent.parent/"data")
    parser.add_argument("--reviews-db", type=Path, default=Path("build/reviews.sqlite3"), help="Private local correction queue.")
    parser.add_argument("--rarity-db", type=Path, default=Path("build/rarity.sqlite3"), help="Private local frequency and play store.")
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--output", type=Path, default=Path("build/catalog.json"))
    sub.add_parser("audit")
    playtest_audit = sub.add_parser("playtest-audit", help="Operator: private aggregate beta diagnostics (read-only).")
    playtest_audit.add_argument("--summary-only", action="store_true", help="Omit per-question detail.")
    sub.add_parser("questions", help="List available question IDs and scope.")
    candidates = sub.add_parser("discover-films", help="Find Wikidata candidates for manual review.")
    candidates.add_argument("question")
    candidates.add_argument("--from-json", type=Path, help="Read saved SPARQL results without network.")
    candidates.add_argument("--output", type=Path, help="Save review-only candidate JSON.")
    check = sub.add_parser("check")
    check.add_argument("question")
    check.add_argument("answer")
    check.add_argument("--playtest", action="store_true", help="Enable provisional curated/native aliases.")
    report = sub.add_parser("report", help="Report a rejected or unresolved answer.")
    report.add_argument("question")
    report.add_argument("answer")
    report.add_argument("--source", default="", help="Optional evidence URL.")
    report.add_argument("--note", default="")
    reports = sub.add_parser("reports", help="List local moderation queue.")
    reports.add_argument("--state", default="pending", choices=["pending","approved_alias","approved_missing","rejected","all"])
    show = sub.add_parser("review-show", help="Inspect a correction report.")
    show.add_argument("report_id")
    decide = sub.add_parser("review-decide", help="Moderator-only local decision; does not publish.")
    decide.add_argument("report_id")
    decide.add_argument("decision", choices=["alias","missing","reject"])
    decide.add_argument("--target", default="", help="Existing canonical answer ID for alias.")
    decide.add_argument("--proposal", type=Path, help="Structured JSON proposal for missing answers.")
    decide.add_argument("--source", default="", help="Verified evidence URL (required for approval).")
    decide.add_argument("--reason", required=True)
    stage = sub.add_parser("review-stage", help="Stage an approved correction in a new data directory.")
    stage.add_argument("report_id")
    stage.add_argument("--output", type=Path, required=True)
    from .rarity import LABELS
    tiers = sub.add_parser("rarity-tiers", help="Show tier labels and scoring policy.")
    tiers.add_argument("--locale", choices=LABELS, default="mixed")
    vote = sub.add_parser("rarity-record", help="Record a strict calibration answer.")
    vote.add_argument("question")
    vote.add_argument("participant")
    vote.add_argument("answer")
    stats = sub.add_parser("rarity-stats", help="Operator: inspect live answer frequencies.")
    stats.add_argument("question")
    freeze = sub.add_parser("rarity-freeze", help="Operator: freeze a reference sample for a question.")
    freeze.add_argument("question")
    snap = sub.add_parser("rarity-snapshot", help="Operator: inspect a frozen reference sample.")
    snap.add_argument("snapshot_id")
    play = sub.add_parser("rarity-play", help="Score one accepted answer against a frozen sample.")
    play.add_argument("snapshot_id")
    play.add_argument("participant")
    play.add_argument("answer")
    play.add_argument("--locale", choices=LABELS, default="mixed")
    publish = sub.add_parser("daily-publish", help="Operator: freeze a daily challenge.")
    publish.add_argument("--date")
    publish.add_argument("--questions", nargs="+")
    sub.add_parser("daily-today", help="Show today's challenge status.")
    start = sub.add_parser("daily-start", help="Start or resume today's round.")
    start.add_argument("participant")
    start.add_argument("--locale", choices=LABELS, default="mixed")
    for command, desc in (("daily-answer","Submit an answer"),("daily-pass","Pass the current question"),("daily-next","Open the next question"),
                          ("daily-report","Report an unresolved answer")):
        action = sub.add_parser(command, help=desc)
        action.add_argument("challenge_id")
        action.add_argument("participant")
        action.add_argument("position", type=int)
        if command not in {"daily-pass","daily-next"}:
            action.add_argument("answer")
        if command=="daily-report":
            action.add_argument("--source",default="")
            action.add_argument("--note",default="")
        else:
            action.add_argument("--locale",choices=LABELS,default="mixed")
    card = sub.add_parser("daily-scorecard", help="View progress or a past scorecard.")
    card.add_argument("participant")
    card.add_argument("--date")
    card.add_argument("--locale",choices=LABELS,default="mixed")
    streak = sub.add_parser("daily-streak", help="View current and longest streak.")
    streak.add_argument("participant")
    args = parser.parse_args()
    catalog = build_catalog(args.data)
    if args.command == "build":
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(catalog, ensure_ascii=False, indent=2, sort_keys=True)+"\n", encoding="utf-8")
        print(f"Built {len(catalog['questions'])} questions in {args.output}")
    elif args.command == "audit":
        print(json.dumps(audit(catalog), ensure_ascii=False, indent=2))
    elif args.command == "playtest-audit":
        from . import playtest
        try:
            result = playtest.audit(catalog, args.rarity_db, args.reviews_db)
            if args.summary_only:
                result.pop("questions")
        except (OSError, ValueError, sqlite3.Error) as exc:
            parser.error(f"Playtest audit failed: {exc}")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.command == "questions":
        for question in catalog["questions"]:
            print(f"{question['id']} ({len(question['answers'])} answers): {question['prompt']}")
    elif args.command.startswith("daily-"):
        from . import daily
        try:
            db = args.rarity_db
            if args.command=="daily-publish":
                result=daily.publish(db,catalog,args.date,args.questions)
            elif args.command=="daily-today":
                result=daily.today(db)
            elif args.command=="daily-start":
                result=daily.start(db,catalog,args.participant,locale=args.locale)
            elif args.command=="daily-answer":
                result=daily.answer(db,args.challenge_id,args.participant,args.position,args.answer,locale=args.locale)
            elif args.command=="daily-next":
                result=daily.advance(db,args.challenge_id,args.participant,args.position,locale=args.locale)
            elif args.command=="daily-pass":
                result=daily.pass_question(db,args.challenge_id,args.participant,args.position,locale=args.locale)
            elif args.command=="daily-report":
                result=daily.report(db,args.reviews_db,args.challenge_id,args.participant,args.position,args.answer,
                                    source=args.source,note=args.note)
            elif args.command=="daily-scorecard":
                result=daily.scorecard(db,args.participant,args.date,locale=args.locale)
            else:
                result=daily.streak(db,args.participant)
        except (OSError,ValueError,sqlite3.Error) as exc:
            parser.error(f"Daily round failed: {exc}")
        print(json.dumps(result,ensure_ascii=False,indent=2))
    elif args.command.startswith("rarity-"):
        from . import rarity
        try:
            if args.command == "rarity-tiers":
                result = rarity.tier_guide(args.locale)
            elif args.command == "rarity-record":
                result = rarity.record(args.rarity_db,catalog,args.question,args.participant,args.answer)
            elif args.command == "rarity-stats":
                result = rarity.stats(args.rarity_db,catalog,args.question)
            elif args.command == "rarity-freeze":
                result = rarity.freeze(args.rarity_db,catalog,args.question)
            elif args.command == "rarity-snapshot":
                result = rarity.snapshot_info(args.rarity_db,args.snapshot_id)
            else:
                result = rarity.play(args.rarity_db,args.snapshot_id,args.participant,args.answer,locale=args.locale)
        except (OSError,ValueError,sqlite3.Error) as exc:
            parser.error(f"Rarity workflow failed: {exc}")
        print(json.dumps(result,ensure_ascii=False,indent=2))
    elif args.command in {"report","reports","review-show","review-decide","review-stage"}:
        from . import reviews
        try:
            if args.command == "report":
                result = reviews.submit(args.reviews_db,catalog,args.question,args.answer,
                                        source=args.source,note=args.note)
            elif args.command == "reports":
                result = reviews.list_reports(args.reviews_db,args.state,catalog)
            elif args.command == "review-show":
                result = reviews.get_report(args.reviews_db,args.report_id,catalog)
            elif args.command == "review-decide":
                proposal = json.loads(args.proposal.read_text(encoding="utf-8")) if args.proposal else None
                result = reviews.decide(args.reviews_db,args.data,args.report_id,args.decision,
                                        target=args.target,proposal=proposal,source=args.source,reason=args.reason)
            else:
                result = reviews.stage(args.reviews_db,args.data,args.report_id,args.output)
        except (OSError,ValueError,sqlite3.Error) as exc:
            parser.error(f"Correction workflow failed: {exc}")
        print(json.dumps(result,ensure_ascii=False,indent=2))
    elif args.command == "discover-films":
        from .wikidata import discover, candidate_report
        question = next((q for q in catalog["questions"] if q["id"] == args.question),None)
        if not question or "filmography" not in question:
            parser.error("Choose a cinema question (see python -m engine questions).")
        try:
            payload = (json.loads(args.from_json.read_text(encoding="utf-8"))
                       if args.from_json else discover(question["filmography"]["wikidata_person_id"],
                                                             credit_kinds=question["filmography"]["credit_kinds"]))
            result = candidate_report(payload, question)
        except (OSError, ValueError) as exc:
            parser.error(f"Candidate discovery failed: {exc}")
        output = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(output, encoding="utf-8")
            print(f"Saved {result['candidate_count']} review-only candidates to {args.output}")
        else:
            print(output, end="")
    else:
        try:
            result = AnswerMatcher(catalog, allow_unreviewed_aliases=args.playtest).validate(args.question, args.answer)
        except KeyError as exc:
            parser.error(str(exc))
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
