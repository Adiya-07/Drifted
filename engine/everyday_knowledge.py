"""Compile shared entities into independently scored, prompt-specific answer banks."""
import csv
from pathlib import Path

from .catalog import normalize, require_id
from .everyday_modifiers import GROUPS
from .rarity import TIER_IDS

SOURCE = "drifted-everyday-shared"
ROOT = Path(__file__).resolve().parents[1] / "data/global-content"


def compile_banks(prompts, facts):
    banks = {}
    owners = {}
    for row in prompts:
        key = row["key"]
        require_id(key, "everyday relation")
        if key in banks or not row["prompt"].strip():
            raise ValueError(f"Invalid everyday prompt: {key}")
        banks[key] = dict(source=SOURCE, category=row["theme"], family=row["family"], prompt=row["prompt"],
                          answers={tier: [] for tier in TIER_IDS}, modifiers={})
        owners[key] = set()

    entities = set()
    for fact in facts:
        name = fact["name"]
        if normalize(name) in entities:
            raise ValueError(f"Duplicate everyday entity: {name}")
        entities.add(normalize(name))
        links = {}
        for link in fact["links"].split():
            key, tier = link.split(":")
            if key not in banks or key in links or tier not in TIER_IDS:
                raise ValueError(f"Bad link for {name}: {link}")
            links[key] = tier
        if not links:
            raise ValueError(f"No links for {name}")
        labels = {key: [name] for key in links}
        aliases = fact["aliases"].split("|") if fact["aliases"] else []
        for item in aliases:
            scope, sep, alias = item.partition("=")
            if sep and scope not in links:
                raise ValueError(f"Unknown alias scope: {item}")
            for key in [scope] if sep else links:
                labels[key].append(alias if sep else item)
        groups = fact["modifiers"].split()
        if set(groups) - GROUPS.keys():
            raise ValueError(f"Unknown adjective group for {name}")
        for key, tier in links.items():
            for label in labels[key]:
                token = normalize(label)
                if not token or len(label) > 120 or token in owners[key]:
                    raise ValueError(f"Duplicate or invalid {key} label: {label} ({name})")
                owners[key].add(token)
            banks[key]["answers"][tier].append(labels[key])
            allowed = groups.copy()
            if key in {"wood", "paper", "glass"}:
                allowed.append("material-" + key)
            if allowed:
                banks[key]["modifiers"][name] = allowed
    return {"everyday-" + key: bank for key, bank in banks.items()}


def load():
    with (ROOT / "everyday-prompts.tsv").open(encoding="utf8", newline="") as prompts, \
         (ROOT / "everyday-facts.tsv").open(encoding="utf8", newline="") as facts:
        return compile_banks(csv.DictReader(prompts, delimiter="\t"),
                             csv.DictReader(facts, delimiter="\t"))
