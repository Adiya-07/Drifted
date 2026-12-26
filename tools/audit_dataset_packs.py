"""Inspect candidate dataset packs without extracting or importing their contents.

Usage: python -m tools.audit_dataset_packs /path/to/upload/*.zip
Counts named records rather than treating generated MCQs as independent facts.
"""
from argparse import ArgumentParser
from collections import Counter
import csv
import io
import json
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

MAX_MEMBER_BYTES = 32 * 1024 * 1024


def rows(archive, name):
    members = [entry for entry in archive.infolist()
               if not entry.is_dir() and Path(entry.filename).name == name]
    if len(members) != 1 or members[0].file_size > MAX_MEMBER_BYTES:
        raise ValueError(f"Expected one bounded {name} member")
    with archive.open(members[0]) as stream:
        with io.TextIOWrapper(stream, encoding="utf-8-sig", newline="") as text:
            reader = csv.DictReader(text)
            if not reader.fieldnames:
                raise ValueError(f"Missing CSV headers: {name}")
            for row in reader:
                if None in row or any(value is None for value in row.values()):
                    raise ValueError(f"Malformed CSV row: {name}")
                yield row


def summarize(path):
    with ZipFile(path) as archive:
        facts = list(rows(archive, "facts.csv"))
        questions = sum(1 for _ in rows(archive, "questions.csv"))
    ids = [row["fact_id"] for row in facts]
    if len(ids) != len(set(ids)) or any(not row["name"].strip() for row in facts):
        raise ValueError("Duplicate fact ID or empty entity name")
    references = sum(
        bool(urlsplit(row.get("reference_url", "")).hostname)
        and urlsplit(row.get("reference_url", "")).scheme == "https"
        for row in facts
    )
    return {
        "pack": Path(path).name, "named_records": len(facts),
        "generated_question_rows": questions,
        "records_with_https_reference": references,
        "verification_statuses": dict(Counter(row.get("verification_status", "missing") for row in facts)),
        "note": "Candidate inventory only. A link or generated question is not proof of correctness or rarity.",
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("packs", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps([summarize(pack) for pack in args.packs], indent=2))


if __name__ == "__main__":
    main()
