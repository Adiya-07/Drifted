"""Explicit Explore-only question scope, independent of ranked rotation."""
import json
from pathlib import Path

MODES = ("regional", "global")

def load(data, catalog):
    path = Path(data) / "question-pools.json"
    if not path.exists():
        return None
    mapping = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(mapping, dict) or set(mapping) != {q["id"] for q in catalog["questions"]}:
        raise ValueError("Explore pool inventory does not match catalog")
    if any(v not in (*MODES, "shared") for v in mapping.values()):
        raise ValueError("Invalid Explore pool assignment")
    return mapping

def select(questions, pool, mapping):
    if pool is None:
        return questions
    if pool not in MODES:
        raise ValueError("Unknown Explore pool")
    if mapping is None:
        raise ValueError("Explore pool inventory is unavailable")
    return [q for q in questions if mapping[q["id"]] in (pool, "shared")]
