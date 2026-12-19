"""Local command-line runner; no network or dependencies required."""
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
    else:
        try:
            result = AnswerMatcher(catalog, allow_unreviewed_aliases=args.playtest).validate(args.question, args.answer)
        except KeyError as exc:
            parser.error(str(exc))
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
