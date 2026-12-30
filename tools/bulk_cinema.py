"""Import bounded Wikidata film facts; no competitor data or inferred credits.

Snapshots are CSV result sets from the fixed queries below. Download and
retain the source bytes with a SHA-256 pin before building a review catalog.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from io import StringIO
from pathlib import Path
import re
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen

from tools.bulk_import import Candidate, Question, Source, snapshot_bytes, valid_label, MAX_RAW

WD = "https://query.wikidata.org/sparql"
LICENSE = "https://www.wikidata.org/wiki/Wikidata:Copyright"
FILM = Question("bulk-world-films", "Name a film.", "cinema",
                "English or language-neutral labelled works explicitly typed as films in the Wikidata snapshot. "
                "Includes feature films, documentaries and shorts; excludes TV series. "
                "Identical normalized titles count as one spelling. Partial review bank.")
GENRES = {
    "Q157443": "comedy",
    "Q200092": "horror",
    "Q130232": "drama",
    "Q188473": "action",
    "Q471839": "science-fiction",
}
ROLES = {"P161": ("actor", "cast member"), "P57": ("director", "director")}
RECIPES = {
    "films": (
        ("film", "label"), 20000,
        'SELECT DISTINCT ?film ?label WHERE { ?film wdt:P31 wd:Q11424; rdfs:label ?label. FILTER(LANG(?label)="en") } LIMIT 20000',
    ),
    "genres": (
        ("film", "label", "genre"), 25000,
        'SELECT DISTINCT ?film ?label ?genre WHERE { VALUES ?genre { wd:Q157443 wd:Q200092 wd:Q130232 wd:Q188473 wd:Q471839 } ?film wdt:P31 wd:Q11424; wdt:P136 ?genre; rdfs:label ?label. FILTER(LANG(?label)="en") } LIMIT 25000',
    ),
    "credits": (
        ("person", "label", "film", "role"), 20000,
        'SELECT DISTINCT ?person ?label ?film ?role WHERE { VALUES ?role { wdt:P161 wdt:P57 } ?film wdt:P31 wd:Q11424; ?role ?person. ?person wdt:P31 wd:Q5; rdfs:label ?label. FILTER(LANG(?label)="en") } LIMIT 20000',
    ),
}
# The multi-genre query can be dominated by a single genre. Separate
# bounded recipes provide coverage without pretending the mixed result is balanced.
for genre_id, genre_name in GENRES.items():
    RECIPES["genre-" + genre_name] = (
        ("film", "label", "genre"), 6000,
        'SELECT DISTINCT ?film ?label ?genre WHERE { VALUES ?genre { wd:' + genre_id
        + ' } ?film wdt:P31 wd:Q11424; wdt:P136 ?genre; rdfs:label ?label. '
        + 'FILTER(LANG(?label)="en") } LIMIT 6000',
    )
for prop, (role_name, _) in ROLES.items():
    RECIPES["credit-" + role_name] = (
        ("person", "label", "film", "role"), 8000,
        'SELECT DISTINCT ?person ?label ?film ?role WHERE { VALUES ?role { wdt:' + prop
        + ' } ?film wdt:P31 wd:Q11424; ?role ?person. ?person wdt:P31 wd:Q5; '
        + 'rdfs:label ?label. FILTER(LANG(?label)="en") } LIMIT 8000',
    )

# Deliberately editorial seeds, not a holdout or measured popularity prior.
# Every seed still needs the same explicit source claims.
COMMON_FILMS = (
    "Die Hard", "Home Alone", "The Exorcist", "The Godfather", "Titanic",
    "Jaws", "Alien", "The Dark Knight", "The Matrix", "Jurassic Park",
    "The Lord of the Rings: The Fellowship of the Ring", "Star Wars",
    "The Shawshank Redemption", "Forrest Gump", "Inception", "Interstellar",
    "The Avengers", "Black Panther", "The Lion King", "Finding Nemo",
    "Toy Story", "Frozen", "Paranormal Activity", "The Conjuring",
    "The Ring", "Halloween", "Scream", "Psycho", "The Shining",
    "The Hangover", "Mr. Bean's Holiday", "Dumb and Dumber", "Groundhog Day",
    "Mean Girls", "Bruce Almighty", "The Mask", "Rush Hour", "Speed",
    "Terminator 2: Judgment Day", "Gladiator", "Mad Max: Fury Road",
    "Mission: Impossible", "The Raid", "Seven Samurai", "Parasite",
    "Spirited Away", "3 Idiots", "Dangal", "RRR", "Baahubali: The Beginning",
)
COMMON_PEOPLE = (
    "Tom Cruise", "Christopher Nolan", "Steven Spielberg", "James Cameron",
    "Martin Scorsese", "Quentin Tarantino", "Ridley Scott", "Alfred Hitchcock",
    "Stanley Kubrick", "Francis Ford Coppola", "Peter Jackson", "Greta Gerwig",
    "Sofia Coppola", "Bong Joon-ho", "Akira Kurosawa", "Hayao Miyazaki",
    "S. S. Rajamouli", "Mani Ratnam", "Aamir Khan", "Shah Rukh Khan",
    "Leonardo DiCaprio", "Brad Pitt", "Tom Hanks", "Denzel Washington",
    "Morgan Freeman", "Robert Downey Jr.", "Scarlett Johansson", "Meryl Streep",
    "Emma Watson", "Natalie Portman", "Jackie Chan", "Bruce Lee",
    "Keanu Reeves", "Angelina Jolie", "Will Smith", "Samuel L. Jackson",
)

def literal_values(labels):
    import json
    return "VALUES ?label { " + " ".join(json.dumps(v) + "@" + lang for v in labels for lang in ("en", "mul")) + " } "

RECIPES["common-films"] = (
    ("film", "label"), 1000,
    "SELECT DISTINCT ?film ?label WHERE { " + literal_values(COMMON_FILMS)
    + " ?film wdt:P31 wd:Q11424; rdfs:label ?label. } LIMIT 1000",
)
RECIPES["common-genres"] = (
    ("film", "label", "genre"), 1000,
    "SELECT DISTINCT ?film ?label ?genre WHERE { " + literal_values(COMMON_FILMS)
    + " VALUES ?genre { " + " ".join("wd:" + q for q in GENRES)
    + " } ?film wdt:P31 wd:Q11424; wdt:P136 ?genre; rdfs:label ?label. } LIMIT 1000",
)
RECIPES["common-credits"] = (
    ("person", "label", "film", "role"), 8000,
    "SELECT DISTINCT ?person ?label ?film ?role WHERE { " + literal_values(COMMON_PEOPLE)
    + " VALUES ?role { wdt:P161 wdt:P57 } ?person wdt:P31 wd:Q5; rdfs:label ?label."
    + " ?film wdt:P31 wd:Q11424; ?role ?person. } LIMIT 8000",
)

ENTITY = re.compile(r"https?://www\.wikidata\.org/entity/(Q[1-9][0-9]*)\Z")
PROPERTY = re.compile(r"https?://www\.wikidata\.org/prop/direct/(P[1-9][0-9]*)\Z")


def query_url(recipe):
    return WD + "?" + urlencode({"query": RECIPES[recipe][2]}, quote_via=quote)


def genre_question(qid):
    genre = GENRES[qid]
    article = "an" if genre == "action" else "a"
    return Question("bulk-world-film-" + genre, f"Name {article} {genre.replace('-', ' ')} film.", "cinema",
                    "Wikidata English or language-neutral film labels with an explicit genre claim for "
                    f"{genre} ({qid}); partial, review-only. Identical normalized titles count once.")


def credit_question(prop):
    role, claim = ROLES[prop]
    article = "an" if role == "actor" else "a"
    return Question("bulk-world-film-" + role, f"Name {article} {role} credited in a film.", "cinema",
                    f"English or language-neutral labelled people with an explicit {claim} claim ({prop}) on "
                    "an item typed as a film; not inferred from occupation. "
                    "Identical normalized names count once; partial review bank.")


def identifier(value, pattern):
    match = pattern.fullmatch(value or "")
    if not match:
        raise ValueError(f"Invalid Wikidata identifier: {value!r}")
    return match[1]


def read_snapshot(path):
    path = Path(path)
    recipe = path.name.removesuffix(".gz").removesuffix(".csv")
    if path.name not in (recipe + ".csv", recipe + ".csv.gz") or recipe not in RECIPES:
        raise ValueError("Use a registered Wikidata cinema recipe CSV snapshot")
    columns, limit, _ = RECIPES[recipe]
    raw = snapshot_bytes(path)
    source = Source("wikidata-cinema-" + recipe, query_url(recipe), "Wikidata", "CC0-1.0",
                    f"Structured Wikidata claims, English labels (editorial seeds also match language-neutral labels); {LICENSE}. "
                    "Fixed bounded query; no source text, posters or inferred membership. "
                    "Local snapshots require source and content review.",
                    hashlib.sha256(raw).hexdigest())
    rows = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if tuple(rows.fieldnames or ()) != columns:
        raise ValueError(f"Unexpected {recipe} CSV header")
    counts, records = Counter(), defaultdict(dict)
    for row in rows:
        counts["raw_rows"] += 1
        if counts["raw_rows"] > limit or None in row or any(v is None for v in row.values()):
            raise ValueError(f"Malformed or oversized {recipe} snapshot")
        film = identifier(row["film"], ENTITY)
        label = row["label"]
        if columns[-1] == "role":
            person = identifier(row["person"], ENTITY)
            prop = identifier(row["role"], PROPERTY)
            if prop not in ROLES or (recipe.startswith("credit-") and recipe != "credit-" + ROLES[prop][0]):
                raise ValueError("Unexpected film credit property")
            spec, ident = credit_question(prop), person
        elif columns[-1] == "genre":
            genre = identifier(row["genre"], ENTITY)
            if genre not in GENRES or (recipe.startswith("genre-") and recipe != "genre-" + GENRES[genre]):
                raise ValueError("Unexpected film genre")
            spec, ident = genre_question(genre), film
        else:
            spec, ident = FILM, film
        if recipe.startswith("common-") and label not in (
                COMMON_PEOPLE if columns[-1] == "role" else COMMON_FILMS):
            raise ValueError("Unexpected editorial seed label")
        if not valid_label(label):
            counts["invalid_label_rows"] += 1
            continue
        # A QID must have one English label per question. Repeated credit
        # witnesses are grouped, not counted as distinct actors/directors.
        entries = records[spec]
        if ident in entries:
            previous, witnesses = entries[ident]
            if previous != label:
                raise ValueError(f"Conflicting English labels for {ident}")
            counts["duplicate_record_rows"] += 1
            witnesses.add(film)
        else:
            entries[ident] = (label, {film})
    if not records:
        raise ValueError(f"No eligible rows in {recipe}")
    banks = {}
    for spec, entries in records.items():
        bank = []
        for ident, (label, witnesses) in sorted(entries.items()):
            facts = {"wikidata_id": ident, "film_type": "Q11424",
                     "film_witnesses": sorted(witnesses)}
            if columns[-1] == "genre":
                facts["genre_id"] = next(k for k in GENRES if genre_question(k) == spec)
            if columns[-1] == "role":
                facts["credit_property"] = next(k for k in ROLES if credit_question(k) == spec)
                facts["person_type"] = "Q5"
            bank.append(Candidate(source.key, ident, label, (), facts))
        banks[spec] = bank
    if columns[-1] == "genre":
        # Every genre row also proves the general film membership. Union by
        # Wikidata ID before the spelling-level dedupe in the shared compiler.
        general = {}
        for bank in banks.values():
            for row in bank:
                genre = row.facts["genre_id"]
                if row.record not in general:
                    general[row.record] = (row.label, {genre})
                else:
                    label, genres = general[row.record]
                    if label != row.label:
                        raise ValueError(f"Conflicting English labels for {row.record}")
                    genres.add(genre)
        banks[FILM] = [
            Candidate(source.key, ident, label, (),
                      {"wikidata_id": ident, "film_type": "Q11424",
                       "film_witnesses": [ident], "genre_ids": sorted(genres)})
            for ident, (label, genres) in sorted(general.items())
        ]
    counts["eligible_memberships"] = sum(map(len, banks.values()))
    counts["question_banks"] = len(banks)
    return source, banks, dict(counts)


def download(recipe, directory):
    """Fetch exactly one bounded query; validation precedes publication."""
    directory = Path(directory)
    if not directory.is_dir():
        raise ValueError("Create the snapshot directory first")
    target = directory / (recipe + ".csv")
    if target.exists():
        raise ValueError(f"Refusing to overwrite {target}")
    from tempfile import TemporaryDirectory
    with TemporaryDirectory(dir=directory) as tmp:
        staging = Path(tmp) / target.name
        request = Request(query_url(recipe), headers={
            "User-Agent": "DriftedData/1.0 (https://github.com/Adiya-07/Drifted)",
            "Accept": "text/csv",
        })
        with urlopen(request, timeout=100) as response:
            if response.status != 200:
                raise ValueError(f"Unexpected source status {response.status}")
            data = response.read(MAX_RAW + 1)
        if len(data) > MAX_RAW:
            raise ValueError("Oversized Wikidata snapshot")
        staging.write_bytes(data)
        source, _, counts = read_snapshot(staging)
        if target.exists():
            raise ValueError(f"Refusing to overwrite {target}")
        staging.rename(target)
    return {"file": str(target), "sha256": source.sha256, **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recipe", choices=RECIPES, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    import json
    print(json.dumps(download(args.recipe, args.out), indent=2))


if __name__ == "__main__":
    main()
