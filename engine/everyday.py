"""Original open-ended answer banks for casual Global Explore only."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from .catalog import normalize, require_id
from .rarity import TIER_IDS
from .everyday_modifiers import add_subtypes, compile_collections, compile_modifiers
from . import everyday_knowledge

PATH = Path(__file__).resolve().parents[1] / "data/global-content/everyday.json"
SOURCE = "drifted-everyday-v1"
SHARED = everyday_knowledge.SOURCE


@lru_cache(maxsize=1)
def banks():
    legacy = json.loads(PATH.read_text(encoding="utf8"))
    shared = everyday_knowledge.load()
    if shared.keys() & legacy.keys():
        raise ValueError("Everyday question ID conflict")
    return {**legacy, **shared}


def compile_question(key, row, snapshot_date):
    require_id(key, "everyday question")
    source = row.get("source", SOURCE)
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
            answers.append(dict(id=aid, name=name, source_ids=[source],
                                aliases=[dict(text=v, basis="reviewed") for v in variants]))
            tiers[aid] = tier
    if not answers:
        raise ValueError(f"Empty bank: {key}")
    question = dict(id=key, category=row["category"], scope="global", prompt=row["prompt"],
                accepted_scope="Give one answer. You can report a valid guess we missed.",
                version=row.get("version", 1), as_of=snapshot_date, expected_answers=len(answers), answers=answers,
                source_ids=[source], review_only=True, expanded_beta=True, explore_tiers=tiers,
                everyday=True)
    add_subtypes(key, answers)
    modifiers = compile_modifiers(key, answers, row.get("modifiers", {}))
    if modifiers:
        question["everyday_modifiers"] = modifiers
    collections = compile_collections(answers)
    if collections:
        question["everyday_collections"] = collections
    return question


def extend(catalog, mapping):
    existing = {q['id'] for q in catalog['questions']}
    if {SOURCE, SHARED} & catalog["sources"].keys() or banks().keys() & (existing | mapping.keys()):
        raise ValueError("Everyday content already installed or ID conflict")
    additions = [compile_question(key, row, catalog["snapshot_date"]) for key, row in banks().items()]
    catalog['sources'][SOURCE] = dict(
        url="https://github.com/Adiya-07/Drifted/blob/feature/manta-pressure/data/global-content/everyday.json",
        licence="Original editorial content", attribution="Drifted, everyday answer banks")
    catalog["sources"][SHARED] = dict(
        url="https://github.com/Adiya-07/Drifted/blob/feature/manta-pressure/data/global-content/everyday-facts.tsv",
        licence="Original editorial content", attribution="Drifted, shared everyday facts")
    catalog['questions'].extend(additions)
    mapping.update({q['id']: 'global' for q in additions})
