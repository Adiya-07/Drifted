"""One-way title inheritance for the expanded Explore catalog."""
from collections import defaultdict
from hashlib import sha256
import csv
from pathlib import Path

from . import estimates
from .catalog import normalize

SOURCE = "drifted-title-series"
PATH = Path(__file__).resolve().parents[1] / "data/global-content/title-series.tsv"
GAMES = "global12-gaming-all-video-games"
FILMS = "bulk-world-films"
ANIMATION = "global12-cinema-cinema-animation"
GAME_TAGS = {
    "adventure", "fighting", "first-person-shooter", "platform-android",
    "puzzle", "racing", "role-playing", "sports",
}
PARENTS = {"global12-gaming-gaming-" + tag: GAMES for tag in GAME_TAGS}
PARENTS[ANIMATION] = FILMS
ROMAN = dict(zip(("II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"), map(str, range(2, 12))))


def sequel_alias(name):
    """Convert a standalone terminal Roman numeral on explicitly marked series."""
    title, _, last = name.rpartition(" ")
    if not title or last not in ROMAN:
        raise ValueError(f"Expected a numbered title: {name}")
    return title + " " + ROMAN[last]


def inherit(parent, children):
    # Treat multiple owners, homonyms and pending labels as occupied. An alias
    # in a narrow category is not automatically unambiguous in a wider one.
    owners = defaultdict(set)
    canonical = {}
    for a in parent["answers"]:
        key = normalize(a["name"])
        canonical[key] = a
        owners[key].add(a["id"])
        for alias in a["aliases"]:
            owners[normalize(alias["text"])].add(a["id"])

    evidence = defaultdict(set)
    names = {}
    variants = defaultdict(dict)
    targets = defaultdict(set)
    for child in children:
        for a in child["answers"]:
            key = normalize(a["name"])
            names.setdefault(key, a["name"])
            evidence[key].update(a["source_ids"])
            for alias in a["aliases"]:
                if alias["basis"] == "reviewed":
                    token = normalize(alias["text"])
                    variants[key][token] = alias["text"]
                    targets[token].add(key)

    tiers = dict(estimates.for_question(parent))
    records = {a["id"]: a for a in parent["answers"]}
    sources = set(parent["source_ids"])
    for key, name in names.items():
        if key in owners and (key not in canonical or len(owners[key]) != 1):
            continue
        if key in canonical:
            original = canonical[key]
            # No alias transfer between two differently titled works.
            if original["name"].casefold() != name.casefold():
                continue
        else:
            if targets.get(key, set()) - {key}:
                continue
            aid = parent["id"] + "-linked-" + sha256(key.encode()).hexdigest()[:24]
            original = dict(id=aid, name=name, source_ids=[], aliases=[])
            tiers[aid] = "rare"  # neutral estimate, never borrow the child's reward
        additions = [dict(text=label, basis="reviewed")
                     for token, label in variants[key].items()
                     if token not in owners and token not in names and targets[token] == {key}]
        if not additions and key in canonical:
            continue
        refs = sorted(set(original["source_ids"]) | evidence[key])
        sources.update(refs)
        records[original["id"]] = dict(original, source_ids=refs, aliases=original["aliases"] + additions)
    return dict(parent, answers=list(records.values()), expected_answers=len(records),
                explore_tiers=tiers, expanded_beta=True, source_ids=sorted(sources))


def title_rows():
    groups = defaultdict(list)
    with PATH.open(encoding="utf8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            name = row["title"]
            labels = (row["aliases"] or "").split("|") if row["aliases"] else []
            aliases = [sequel_alias(name) if label == "#number" else label for label in labels]
            if row["groups"] == "animation" and " Film:" in name:
                aliases.append(name.replace(" Film:", " Movie:"))
            for tag in row["groups"].split():
                if tag not in GAME_TAGS and tag != "animation":
                    raise ValueError(f"Unknown title group {tag}")
                key = ANIMATION if tag == "animation" else "global12-gaming-gaming-" + tag
                groups[key].append((name, aliases, "familiar"))
    return groups


def apply(catalog):
    groups = defaultdict(list)
    for question in catalog["questions"]:
        parent = PARENTS.get(question["id"])
        if parent:
            # Use reviewed movie titles only. The historical animation pack
            # also contains TV productions outside the film prompt's scope.
            if parent == FILMS:
                question = dict(question, answers=[
                    a for a in question["answers"]
                    if SOURCE in a["source_ids"] or "drifted-explore-review-15" in a["source_ids"]
                ])
            groups[parent].append(question)
    catalog["questions"] = [inherit(q, groups[q["id"]]) if q["id"] in groups else q
                            for q in catalog["questions"]]


# Do not invent a particular sequel on a series-only guess. Only suggest
# titles already eligible for the current question, in editorial order.
SERIES = (
    (("forza", "froza"), ("Forza Horizon", "Forza Motorsport", "Forza Horizon 5")),
    (("asphalt",), ("Asphalt 8: Airborne", "Asphalt 9: Legends", "Asphalt Nitro")),
    (("doraemon", "doremon"), ("Stand by Me Doraemon", "Doraemon: Nobita's Dinosaur",
                              "Doraemon: Nobita's Treasure Island")),
    (("pokemon", "pokémon"), ("Pokémon: The First Movie", "Pokémon the Movie 2000",
                              "Pokémon Heroes")),
    (("onepiece",), ("One Piece Film: Gold", "One Piece Film: Red", "One Piece Film: Z")),
    (("shinchan",), ("Shin-chan: Bungle in the Jungle", "Crayon Shin-chan: The Adult Empire Strikes Back")),
)


def series_choices(qid, key, index):
    if qid in (ANIMATION, FILMS):
        suffixes = ("", "movies", "films")
    elif qid in (GAMES, "global12-gaming-gaming-racing", "global12-gaming-gaming-platform-android"):
        suffixes = ("", "games")
    else:
        return []
    for roots, titles in SERIES:
        if not any(key == root + suffix for root in roots for suffix in suffixes):
            continue
        choices = {}
        for title in titles:
            hits = index.get(normalize(title), {})
            if len(hits) == 1:
                answer = next(iter(hits.values()))
                choices[answer["id"]] = {"id": answer["id"], "name": answer["name"]}
        if len(choices) > 1:
            return list(choices.values())
    return []
