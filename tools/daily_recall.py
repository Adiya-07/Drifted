"""Frozen January editorial checks using the same strict matcher as Daily."""
import csv
from collections import Counter
from pathlib import Path
from engine.catalog import build_catalog, normalize
from engine.match import AnswerMatcher

ROOT = Path(__file__).resolve().parents[1]


def run(season_only=False):
    catalog = build_catalog(ROOT / "data")
    matcher = AnswerMatcher(catalog)
    rows, seen = [], set()
    fixture = "season19.tsv" if season_only else "daily19.tsv"
    with (ROOT / "tests/fixtures" / fixture).open(encoding="utf8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            key, guess = row["question"], row["guess"]
            entry = (key, normalize(guess))
            if entry in seen or row["kind"] not in {"valid", "invalid"}:
                raise ValueError(entry)
            seen.add(entry)
            result = matcher.validate(key, guess)
            direct = result["status"] == "accepted"
            verdict = ("accepted" if direct else "miss") if row["kind"] == "valid" else (
                "false_accept" if direct else "rejected")
            rows.append(dict(**row, verdict=verdict, status=result["status"],
                             matched=result.get("answer", {}).get("name", ""),
                             suggestions=" | ".join(x["name"] for x in result.get("candidates", []))))
    return rows


if __name__ == "__main__":
    import sys
    from argparse import ArgumentParser
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--season", action="store_true", help="Test all 62 scheduled prompts")
    report = run(parser.parse_args().season)
    writer = csv.DictWriter(sys.stdout, fieldnames=report[0], delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(report)
    print(dict(Counter(r["verdict"] for r in report)), file=sys.stderr)
