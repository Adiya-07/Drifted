"""Catalog CLI; only optional live candidate discovery uses the network."""
import argparse
import json
from pathlib import Path

from .catalog import audit, build_catalog
from .match import AnswerMatcher


def main() -> None:
    parser = argparse.ArgumentParser(description="South Indian trivia dataset builder")
    parser.add_argument("--data", type=Path, default=Path(__file__).resolve().parent.parent/"data")
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--output", type=Path, default=Path("build/catalog.json"))
    sub.add_parser("audit")
    sub.add_parser("questions", help="List available question IDs and scope.")
    candidates = sub.add_parser("discover-films", help="Find Wikidata candidates for manual review.")
    candidates.add_argument("question")
    candidates.add_argument("--from-json", type=Path, help="Read saved SPARQL results without network.")
    candidates.add_argument("--output", type=Path, help="Save review-only candidate JSON.")
    check = sub.add_parser("check")
    check.add_argument("question")
    check.add_argument("answer")
    check.add_argument("--playtest", action="store_true", help="Enable provisional curated/native aliases.")
    args = parser.parse_args()
    catalog = build_catalog(args.data)
    if args.command == "build":
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(catalog, ensure_ascii=False, indent=2, sort_keys=True)+"\n", encoding="utf-8")
        print(f"Built {len(catalog['questions'])} questions in {args.output}")
    elif args.command == "audit":
        print(json.dumps(audit(catalog), ensure_ascii=False, indent=2))
    elif args.command == "questions":
        for question in catalog["questions"]:
            print(f"{question['id']} ({len(question['answers'])} answers): {question['prompt']}")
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
