"""Load evidence-backed, question-specific corrections from a versioned ledger."""
from __future__ import annotations

from urllib.parse import urlsplit
import re

from .catalog import normalize, read_csv

COLUMNS = ("report_id", "question_id", "question_version", "kind", "answer_id", "label", "source_id")
KINDS = {"alias", "missing"}
REPORT_ID = re.compile(r"[0-9a-f]{32}\Z")


def evidence_url(value: str) -> str:
    """Validate a reference, not its truth. Never fetch submitted links."""
    if not isinstance(value, str) or not value or len(value) > 2048 or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError("Evidence must be a valid HTTPS URL")
    try:
        url = urlsplit(value)
        valid = (url.scheme == "https" and url.hostname and not url.username
                 and not url.password and "@" not in url.netloc and "\\" not in value)
        _ = url.port
    except ValueError as exc:
        raise ValueError("Evidence must be a valid HTTPS URL") from exc
    if not valid:
        raise ValueError("Evidence must be a valid HTTPS URL without credentials")
    return value


def apply_corrections(data_dir, questions, entities, sources):
    """Apply only published ledger entries. Queue contents never feed the matcher."""
    path = data_dir / "corrections.csv"
    if not path.exists():  # compatibility with older catalog snapshots
        return
    seen_reports = set()
    seen_labels = set()
    for row in read_csv(path, set(COLUMNS)):
        rid, qid, aid, label, sid = (row[k] for k in ("report_id", "question_id", "answer_id", "label", "source_id"))
        key = normalize(label)
        if not REPORT_ID.fullmatch(rid) or rid in seen_reports:
            raise ValueError("Invalid or duplicate correction report ID")
        seen_reports.add(rid)
        if qid not in questions or aid not in entities or aid not in {a["id"] for a in questions[qid]["answers"]}:
            raise ValueError("Correction references an answer outside its question")
        q, target = questions[qid], entities[aid]
        version = int(row["question_version"])
        if not 2 <= version <= q["version"] or row["kind"] not in KINDS:
            raise ValueError("Invalid correction version or kind")
        if not key or len(label) > 120 or (qid, key) in seen_labels:
            raise ValueError("Empty or duplicate correction label")
        seen_labels.add((qid, key))
        if (sid != "correction-"+rid or sid not in q["source_ids"] or sid not in sources
                or sources[sid].get("kind") != "answer_correction"):
            raise ValueError("Correction has no registered evidence")
        evidence_url(sources[sid]["url"])
        if row["kind"] == "missing" and sid not in target["source_ids"]:
            raise ValueError("Missing answer correction lacks answer provenance")
        # Do not overwrite existing meanings, even ones currently provisional.
        for other in q["answers"]:
            if other["id"] == aid:
                continue
            labels = [other["name"]] + [a["text"] for a in other["aliases"]]
            if any(normalize(text) == key for text in labels):
                raise ValueError("Correction conflicts with another answer")
        if normalize(target["name"]) != key:
            target["aliases"] = [a for a in target["aliases"] if a["text"] != label]
            target["aliases"].append({"text":label, "basis":"reviewed",
                                      "source_id":sid, "correction_report_id":rid})
