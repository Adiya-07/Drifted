"""Isolated matcher preview for the first source-checked food prompt."""
from __future__ import annotations
import csv
import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse

from engine.catalog import normalize
from tools.india_food_alias_preview import load_aliases
from engine.match import AnswerMatcher

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "docs" / "planning" / "food-street-preview.csv"
QID = "india-street-food"


def build_preview(path=LEDGER):
    native = {k:v for k,v in load_aliases().items() if k[0]==QID} if path == LEDGER else {}
    answers, keys = [], {}
    with path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        if (row["question_id"] != QID or row["review_status"] != "source_checked_candidate"
                or not row["locator"] or not normalize(row["canonical"])
                or urlparse(row["source_url"]).hostname not in {"www.incredibleindia.gov.in", "www.prod.incredibleindia.gov.in"}):
            raise ValueError("Invalid source-checked food candidate")
        name = row["canonical"]
        aid = "preview-" + hashlib.sha256(normalize(name).encode()).hexdigest()[:16]
        aliases = [v.strip() for v in row["alias_candidates"].split("|") if v.strip()]
        aliases += native.pop((QID, normalize(name)), [])
        for v in [name, *aliases]:
            key = normalize(v)
            if not key or (key in keys and keys[key] != aid):
                raise ValueError("Conflicting food candidate label: " + v)
            keys[key] = aid
        # Intentionally only a source-checked preview; alias candidates are
        # accepted here to test possible behavior, not on live question data.
        answers.append({"id": aid, "name": name,
                        "source_ids": [row["source_url"]],
                        "aliases": [{"text": alias, "basis": "reviewed"} for alias in aliases]})
    if native:
        raise ValueError("Unmapped native street-food label")
    return {"questions": [{"id": QID, "prompt": "Name a street food sold in India.",
                           "accepted_scope": "Prepared dishes documented as street food somewhere in India; regional aliases share one identity. Drinks and raw ingredients excluded.",
                           "suffixes": [], "answers": answers}]}


def check_preview(catalog):
    q = catalog["questions"][0]
    matcher = AnswerMatcher(catalog)
    labels = [(a["id"], label) for a in q["answers"]
              for label in [a["name"]] + [alias["text"] for alias in a["aliases"]]]
    direct = sum(matcher.validate(QID, text)["status"] == "accepted"
                 and matcher.validate(QID, text)["answer"]["id"] == aid for aid, text in labels)
    negatives = ["Salt", "Raw rice", "Sugar", "Stone", "Ice cubes", "Hot water", "Table", "Cooking gas",
                 "Knife", "Coriander leaves"]
    false_accepts = [n for n in negatives if matcher.validate(QID, n)["status"] == "accepted"]
    return {"question_id": QID, "candidate_entities": len(q["answers"]),
            "canonical_and_alias_regression_inputs": len(labels), "direct_identity_matches": direct,
            "obvious_negative_controls": len(negatives), "false_accepts": false_accepts,
            "active_import": False, "note": "Curated regression inputs and obvious negatives only; fresh independent review and coverage testing required."}


if __name__ == "__main__":
    print(json.dumps(check_preview(build_preview()), indent=2))
