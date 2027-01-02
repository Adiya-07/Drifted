"""Reviewed beta-only supplements. No changes to ranked or archive data."""
import csv
from hashlib import sha256
from pathlib import Path

from . import estimates, explore_titles
from .catalog import normalize

ROOT = Path(__file__).resolve().parents[1] / "data/global-content"
SOURCE = "drifted-explore-review-15"

# Regional prompts missed five initial probes each. Animation matched just
# one of fourteen follow-ups. Fighting and sports each matched one of five.
PAUSED = frozenset({
    "global12-cinema-cinema-animation",
    "global12-gaming-gaming-fighting", "global12-gaming-gaming-sports",
    "india-films-thriller", "india-lifestyle-business-school",
    "india-lifestyle-engineering-college", "india-lifestyle-hospital",
    "india-lifestyle-law-school", "india-lifestyle-movie-theater",
    "india-lifestyle-online-marketplace", "india-lifestyle-public-enterprise",
    "india-lifestyle-radio-station", "india-lifestyle-railway-company",
    "india-lifestyle-restaurant-hq", "india-lifestyle-textile",
    "india-lifestyle-transport-company", "india-lifestyle-urban-park",
    "india-music-song-malayalam",
})


def active(questions):
    return [q for q in questions if q["id"] not in PAUSED
            and PAUSED.isdisjoint(q.get("parent_questions", ()))]


def supplement(q, rows, source=SOURCE):
    """Reuse a stable ID when present. Reject ambiguous or conflicting aliases."""
    owners = {}
    reviewed = set()
    for a in q["answers"]:
        reviewed.add(normalize(a["name"]))
        reviewed.update(normalize(x["text"]) for x in a["aliases"] if x["basis"] == "reviewed")
        for text in [a["name"], *(x["text"] for x in a["aliases"])]:
            owners.setdefault(normalize(text), {})[a["id"]] = a
    tiers = dict(estimates.for_question(q))
    answers = list(q["answers"])
    for name, aliases, tier in rows:
        token = normalize(name)
        if not token or len(name) > 120 or tier not in estimates.POINTS:
            raise ValueError(f"Invalid supplement for {q['id']}: {name}")
        known = owners.get(token, {})
        if len(known) > 1:
            raise ValueError(f"Ambiguous target {name}")
        if known:
            answer = next(iter(known.values()))
        else:
            aid = q["id"] + "-review-" + sha256(token.encode()).hexdigest()[:24]
            answer = dict(name=name, id=aid, aliases=[], source_ids=[source])
            answers.append(answer)
            tiers[aid] = tier
            owners[token] = {aid: answer}
            reviewed.add(token)
        if token not in reviewed:
            raise ValueError(f"Unreviewed target {name} in {q['id']}")
        for label in aliases:
            key = normalize(label)
            if not key or len(label) > 120 or owners.get(key, {}).keys() - {answer["id"]}:
                raise ValueError(f"Conflicting review alias in {q['id']}: {label}")
            # A named spelling in this overlay is an explicit editorial review
            # for this prompt only. Preserve other pending labels and ranked data.
            if key not in reviewed:
                answer["aliases"] = [x for x in answer["aliases"] if normalize(x["text"]) != key]
                reviewed.add(key)
                answer["aliases"].append(dict(text=label, basis="reviewed"))
                owners[key] = {answer["id"]: answer}
    q.update(answers=answers, expected_answers=len(answers), expanded_beta=True,
             explore_tiers=tiers, source_ids=sorted(set(q["source_ids"]) | {source}))


def apply(catalog):
    if SOURCE in catalog["sources"]:
        raise ValueError("Explore review already applied")
    groups = {}
    with (ROOT / "review-15.tsv").open(encoding="utf8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            aliases = row["aliases"].split("|") if row["aliases"] else []
            for key in row["questions"].split():
                groups.setdefault(key, []).append((row["name"], aliases, row["tier"]))
    titles = explore_titles.title_rows()
    changes = {}
    for q in catalog["questions"]:
        if q["id"] in groups or q["id"] in titles:
            # Some challenge answers share nested data with their parents.
            updated = dict(q, answers=[dict(a, aliases=list(a["aliases"])) for a in q["answers"]])
            if q["id"] in groups:
                supplement(updated, groups[q["id"]])
            if q["id"] in titles:
                supplement(updated, titles[q["id"]], explore_titles.SOURCE)
            changes[q["id"]] = updated
    catalog["sources"][SOURCE] = dict(
        url="https://github.com/Adiya-07/Drifted/blob/feature/manta-pressure/data/global-content/review-15.tsv",
        licence="Original editorial content", attribution="Drifted, reviewed Explore answers")
    catalog["sources"][explore_titles.SOURCE] = dict(
        url="https://github.com/Adiya-07/Drifted/blob/feature/manta-pressure/data/global-content/title-series.tsv",
        licence="Original editorial content", attribution="Drifted, title relationships")
    catalog["questions"] = [changes.get(q["id"], q) for q in catalog["questions"]]
    explore_titles.apply(catalog)
