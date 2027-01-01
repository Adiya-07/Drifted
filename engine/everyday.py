"""Original open-ended answer banks for casual Global Explore only."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from .catalog import normalize, require_id
from .rarity import TIER_IDS
from .everyday_modifiers import compile_modifiers

PATH = Path(__file__).resolve().parents[1] / "data/global-content/everyday.json"
SOURCE = "drifted-everyday-v1"


@lru_cache(maxsize=1)
def banks():
    return json.loads(PATH.read_text(encoding="utf8"))


def compile_question(key, row, snapshot_date):
    require_id(key, "everyday question")
    answers, tiers, owners = [], {}, {}
    for tier, groups in row["answers"].items():
        if tier not in TIER_IDS:
            raise ValueError(f"Unknown tier for {key}: {tier}")
        for name, *variants in groups:
            # IDs survive reordering, adding synonyms and changing provisional tiers.
            aid = key + "-" + sha256(normalize(name).encode()).hexdigest()[:24]
            for label in [name, *variants]:
                token = normalize(label)
                if not token or len(label) > 120 or token in owners:
                    raise ValueError(f"Invalid or duplicate label in {key}: {label}")
                owners[token] = aid
            answers.append(dict(id=aid, name=name, source_ids=[SOURCE],
                                aliases=[dict(text=v, basis="reviewed") for v in variants]))
            tiers[aid] = tier
    if not answers:
        raise ValueError(f"Empty bank: {key}")
    question = dict(id=key, category=row["category"], scope="global", prompt=row["prompt"],
                accepted_scope="Give one answer. You can report a valid guess we missed.",
                version=row.get("version", 1), as_of=snapshot_date, expected_answers=len(answers), answers=answers,
                source_ids=[SOURCE], review_only=True, expanded_beta=True, explore_tiers=tiers,
                everyday=True)
    modifiers = compile_modifiers(key, answers)
    if modifiers:
        question["everyday_modifiers"] = modifiers
    return question


def extend(catalog, mapping):
    existing = {q['id'] for q in catalog['questions']}
    if SOURCE in catalog['sources'] or banks().keys() & (existing | mapping.keys()):
        raise ValueError("Everyday content already installed or ID conflict")
    additions = [compile_question(key, row, catalog["snapshot_date"]) for key, row in banks().items()]
    catalog['sources'][SOURCE] = dict(
        url="https://github.com/Adiya-07/Drifted/blob/feature/manta-pressure/data/global-content/everyday.json",
        licence="Original editorial content", attribution="Drifted, everyday answer banks")
    catalog['questions'].extend(additions)
    mapping.update({q['id']: 'global' for q in additions})
