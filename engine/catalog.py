"""Build and validate a versioned catalog from CSV snapshots."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


def normalize(value: str) -> str:
    """Ignore casing and separators, retaining script letters and vowel marks."""
    text = unicodedata.normalize("NFKC", value).casefold()
    # Preserve a decimal point between digits, e.g. 2.0 is a different title
    # from 20. Other punctuation and separators remain insignificant.
    return "".join(c for i,c in enumerate(text)
                   if unicodedata.category(c)[0] in "LMN"
                   or (c == "." and 0 < i < len(text)-1
                       and text[i-1].isdecimal() and text[i+1].isdecimal()))



def question_fingerprint(catalog: dict, question: dict) -> str:
    """Hash a question's exact answers, scope, version and registered sources."""
    sources = {sid: catalog["sources"][sid] for sid in question["source_ids"]}
    serialized = json.dumps({"question":question,"sources":sources}, ensure_ascii=False,
                            sort_keys=True,separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

def read_csv(path: Path, columns: set[str]) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if set(reader.fieldnames or ()) != columns:
            raise ValueError(f"Unexpected columns in {path.name}")
        rows = []
        for line, row in enumerate(reader, start=2):
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"Malformed CSV at {path.name}:{line}")
            rows.append({k: v.strip() for k, v in row.items()})
    return rows


def require_id(value: str, label: str) -> None:
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value):
        raise ValueError(f"Invalid {label}: {value!r}")


def build_catalog(data_dir: Path) -> dict[str, Any]:
    manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 1:
        raise ValueError("Unsupported schema_version")
    sources = manifest["sources"]
    for sid, metadata in sources.items():
        require_id(sid, "source ID")
        url = urlparse(metadata["url"])
        if url.scheme != "https" or not url.hostname:
            raise ValueError(f"Invalid source URL: {sid}")

    questions: dict[str, dict] = {}
    for question in manifest["questions"]:
        qid = question["id"]
        require_id(qid, "question ID")
        if qid in questions:
            raise ValueError(f"Duplicate question: {qid}")
        if type(question["version"]) is not int or question["version"] < 1:
            raise ValueError(f"Invalid question version: {qid}")
        if type(question["expected_answers"]) is not int or question["expected_answers"] < 1:
            raise ValueError(f"Invalid expected answer count: {qid}")
        if not question["source_ids"] or not set(question["source_ids"]) <= sources.keys():
            raise ValueError(f"Missing question source: {qid}")
        questions[qid] = {**question, "answers": []}

    entities: dict[str, dict] = {}
    canonical_keys: dict[str, set[str]] = defaultdict(set)
    for row in read_csv(data_dir / "answers.csv", {"answer_id","question_id","canonical_name","source_ids"}):
        aid, qid, name = (row[k] for k in ("answer_id", "question_id", "canonical_name"))
        require_id(aid, "answer ID")
        if aid in entities:
            raise ValueError(f"Duplicate answer ID: {aid}")
        if qid not in questions:
            raise ValueError(f"Unknown question: {qid}")
        if questions[qid].get("filmography") is not None:
            raise ValueError(f"Filmography answers must come from film credits: {qid}")
        key = normalize(name)
        if not key:
            raise ValueError(f"Blank canonical answer: {aid}")
        if key in canonical_keys[qid]:
            raise ValueError(f"Duplicate canonical answer within {qid}: {name}")
        canonical_keys[qid].add(key)
        refs = row["source_ids"].split("|")
        if len(refs) != len(set(refs)) or not set(refs) <= set(questions[qid]["source_ids"]):
            raise ValueError(f"Unregistered answer source: {aid}")
        entity = {"id": aid, "name": name, "source_ids": sorted(refs), "aliases": []}
        entities[aid] = entity
        questions[qid]["answers"].append(entity)

    # Multiple aliases may normalize to one key for the same entity (e.g. NTR
    # and N.T.R.). Keep the source spellings; matching deduplicates by entity.
    seen_aliases: set[tuple[str,str]] = set()
    for row in read_csv(data_dir / "aliases.csv", {"answer_id","alias","basis"}):
        aid, alias, basis = (row[k] for k in ("answer_id", "alias", "basis"))
        if aid not in entities:
            raise ValueError(f"Alias points to unknown answer: {aid}")
        if not normalize(alias):
            raise ValueError(f"Empty alias: {aid}")
        if basis not in {"curated_pending_native_speaker_review", "reviewed"}:
            raise ValueError(f"Missing or unrecognized alias basis: {aid}")
        if (aid, alias) in seen_aliases:
            raise ValueError(f"Exact duplicate alias: {aid}/{alias}")
        seen_aliases.add((aid,alias))
        entities[aid]["aliases"].append({"text": alias, "basis": basis})

    if any(q.get("filmography") is not None for q in questions.values()):
        from .cinema import filmography_answers

        for qid, projected in filmography_answers(data_dir, questions, set(sources)).items():
            for entity in projected:
                aid = entity["id"]
                key = normalize(entity["name"])
                if aid in entities or key in canonical_keys[qid]:
                    raise ValueError(f"Duplicate projected film answer: {aid}")
                entities[aid] = entity
                canonical_keys[qid].add(key)
                questions[qid]["answers"].append(entity)

    from .corrections import apply_corrections
    apply_corrections(data_dir, questions, entities, sources)

    for qid, question in questions.items():
        if len(question["answers"]) != question["expected_answers"]:
            raise ValueError(f"{qid}: expected {question['expected_answers']} answers, got {len(question['answers'])}")
        question["answers"].sort(key=lambda a: a["id"])
        for answer in question["answers"]:
            answer["aliases"].sort(key=lambda a: a["text"])

    return {
        "schema_version": 1,
        "snapshot_date": manifest["snapshot_date"],
        "sources": sources,
        "questions": sorted(questions.values(), key=lambda q: q["id"]),
    }


def audit(catalog: dict, *, reviewed_only: bool = False) -> dict:
    report = {"snapshot_date": catalog["snapshot_date"], "questions": [], "total_answers": 0, "total_aliases": 0}
    for question in catalog["questions"]:
        keys: dict[str,set[str]] = defaultdict(set)
        alias_count = 0
        for answer in question["answers"]:
            keys[normalize(answer["name"])].add(answer["id"])
            for alias in answer["aliases"]:
                if reviewed_only and alias["basis"] != "reviewed":
                    continue
                keys[normalize(alias["text"])].add(answer["id"])
                alias_count += 1
        item = {
            "id": question["id"],
            "answers": len(question["answers"]),
            "aliases": alias_count,
            "ambiguous_keys": {k: sorted(v) for k,v in sorted(keys.items()) if len(v) > 1},
        }
        report["questions"].append(item)
        report["total_answers"] += item["answers"]
        report["total_aliases"] += alias_count
    return report
