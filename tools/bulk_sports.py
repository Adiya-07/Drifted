"""Collect bounded sports claims from Wikidata for unranked Global Explore."""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from tools.bulk_import import Candidate, Question, Source, MAX_RAW, raw_bytes, valid_label
from tools.india_source_collect import ENTITY_URI, WD, USER_AGENT

# Key, question, property, claim target, maximum rows.
SCOPES = {
    "footballers": ("Name a footballer who plays or played soccer.", "P106", "Q937857", 12000),
    "cricketers": ("Name a cricketer from any country.", "P106", "Q12299841", 8000),
    "tennis": ("Name a tennis player.", "P106", "Q10833314", 8000),
    "basketball": ("Name a basketball player.", "P106", "Q3665646", 8000),
    "baseball": ("Name a baseball player.", "P106", "Q10871364", 7000),
    "cricket-teams": ("Name a cricket team.", "P31", "Q17376093", 5000),
    "basketball-teams": ("Name a basketball team.", "P31", "Q13393265", 5000),
    "clubs": ("Name a soccer club or one of its teams.", "P31", "Q476028", 10000),
    "leagues": ("Name a sports league.", "P31", "Q623109", 6000),
    "football-leagues": ("Name a soccer league.", "P31", "Q15991303", 4000),
    "events": ("Name a recurring sporting event.", "P31", "Q18608583", 6000),
}


# Specific event series have more precise types than the generic parent.
# Only these identified items may use the additional types below.
EXTRA = {
    "clubs": {"Q7156": "Q103229495"},
    "leagues": dict.fromkeys(("Q155223", "Q1163715", "Q1215884", "Q9448", "Q324867"), "Q15991290"),
    "football-leagues": {"Q82595": "Q135641761"},
    "events": {"Q19317": "Q34542827", "Q5389": "Q135740745", "Q483463": "Q135741070",
               "Q41520": "Q47443726", "Q60874": "Q47443726", "Q43605": "Q47443726",
               "Q33881": "Q866427", "Q18756": "Q34542757"},
}


FOOTBALL_SEEDS = ('Kylian Mbappé', 'Erling Haaland', 'Vinícius Júnior', 'Jude Bellingham', 'Lamine Yamal', 'Mohamed Salah', 'Son Heung-min', 'Sunil Chhetri', 'Alexia Putellas', 'Marta', 'Megan Rapinoe', 'Alex Morgan', 'Sam Kerr', 'Aitana Bonmatí', 'Kevin De Bruyne', 'Harry Kane', 'Luka Modrić', 'Ronaldinho', 'Pelé', 'Diego Maradona')


def query(key):
    if key == "football-extra":
        labels = " ".join(json.dumps(n, ensure_ascii=False) + "@" + lang
                          for n in FOOTBALL_SEEDS for lang in ("en", "mul"))
        return ("SELECT DISTINCT ?item ?label ?kind WHERE { VALUES ?kind { wd:Q937857 } "
                "VALUES ?label { " + labels + " } ?item wdt:P31 wd:Q5; wdt:P106 ?kind; "
                "rdfs:label ?label. } LIMIT 500")
    if key == "highlights":
        pairs = " ".join(f"(wd:{item} wd:{kind})" for group in EXTRA.values()
                         for item, kind in group.items())
        return ("SELECT DISTINCT ?item ?label ?kind WHERE { VALUES (?item ?kind) { "
                + pairs + ' } ?item wdt:P31 ?kind; rdfs:label ?label. '
                + 'FILTER(LANG(?label) IN ("en","mul")) } LIMIT 100')

    _, prop, target, limit = SCOPES[key]
    person = "?item wdt:P31 wd:Q5. " if prop == "P106" else ""
    return (f"SELECT DISTINCT ?item ?label ?kind WHERE {{ VALUES ?kind {{ wd:{target} }} "
            f"?item wdt:{prop} ?kind. {person}?item rdfs:label ?label. "
            'FILTER(LANG(?label) IN ("en","mul")) } LIMIT ' + str(limit))


def url(key):
    return WD + "?" + urlencode({"query": query(key)}, quote_via=quote)


# Editorial variants bound to a specific entity and expected display name.
NAMES = {
    "Q21621995": ("Kylian Mbappé", "Kylian Mbappe", "Mbappé", "Mbappe"),
    "Q28967995": ("Erling Haaland", "Haaland"),
    "Q561004": ("Sunil Chhetri", "Chhetri"),
    "Q615": ("Lionel Messi", "Messi", "Leo Messi"),
    "Q11571": ("Cristiano Ronaldo", "CR7"),
    "Q1426": ("Roger Federer", "Federer"),
    "Q11459": ("Serena Williams",),
    "Q213854": ("Virat Kohli", "Kohli"),
    "Q470774": ("MS Dhoni", "Dhoni", "Mahendra Singh Dhoni"),
    "Q9488": ("Sachin Tendulkar", "Tendulkar"),
    "Q1292535": ("Chennai Super Kings", "CSK"),
    "Q1195237": ("Mumbai Indians", "MI"),
    "Q121783": ("Los Angeles Lakers", "LA Lakers", "Lakers"),
    "Q8682": ("Real Madrid Club de Fútbol", "Real Madrid", "Real Madrid CF"),
    "Q9617": ("Arsenal F.C.", "Arsenal"),
    "Q1130849": ("Liverpool F.C.", "Liverpool"),
    "Q7156": ("FC Barcelona", "Barcelona", "Barça", "Barca"),
    "Q18656": ("Manchester United F.C.", "Manchester United", "Man United", "Man Utd"),
    "Q9448": ("Premier League", "English Premier League", "EPL"),
    "Q396412": ("Indian Premier League", "IPL"),
    "Q155223": ("National Basketball Association", "NBA"),
    "Q1215884": ("National Football League", "NFL"),
    "Q1163715": ("Major League Baseball", "MLB"),
    "Q18756": ("UEFA Champions League", "Champions League", "UCL"),
    "Q5389": ("Olympic Games", "Olympics"),
    "Q41520": ("Wimbledon Championships", "Wimbledon"),
    "Q192202": ("Cricket World Cup", "ICC Cricket World Cup"),
    "Q43605": ("French Open", "Roland Garros"),
}
RECIPES = (*SCOPES, "highlights", "football-extra")
PLAYERS = ("footballers", "cricketers", "tennis", "basketball", "baseball")


def question(key):
    prompt = ("Name a soccer, cricket, tennis, basketball or baseball player."
              if key == "players" else SCOPES[key][0])
    return Question("bulk-sports-" + key, prompt, "sports",
                    "Current and former entries with a matching Wikidata claim. "
                    "Partial global preview. Identical normalized names count once.")


def read_snapshot(path):
    from gzip import GzipFile
    from engine.catalog import normalize

    path = Path(path)
    key = path.name.removesuffix(".gz").removesuffix(".csv")
    if key not in RECIPES or path.name not in (key + ".csv", key + ".csv.gz"):
        raise ValueError("Unregistered sports snapshot")
    raw = raw_bytes(path)
    if path.suffix == ".gz":
        with GzipFile(fileobj=io.BytesIO(raw)) as stream:
            raw = stream.read(MAX_RAW + 1)
        if len(raw) > MAX_RAW:
            raise ValueError("Oversized sports snapshot")
    source = Source("wikidata-sports-" + key, url(key), "Wikidata", "CC0-1.0",
                    "Wikidata structured claims, https://www.wikidata.org/wiki/Wikidata:Copyright. "
                    "Drifted editorial variants are identified in the evidence ledger.",
                    hashlib.sha256(raw).hexdigest())
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if next(rows, None) != ["item", "label", "kind"]:
        raise ValueError("Unexpected sports header")
    counts = Counter()
    labels = defaultdict(set)
    limit = 100 if key == "highlights" else 500 if key == "football-extra" else SCOPES[key][3]
    for row in rows:
        counts["raw_rows"] += 1
        if len(row) != 3 or counts["raw_rows"] > limit:
            raise ValueError("Malformed or oversized sports response")
        item, kind = ENTITY_URI.fullmatch(row[0]), ENTITY_URI.fullmatch(row[2])
        if not item or not kind:
            raise ValueError("Invalid Wikidata identifier")
        ident, target = item[1], kind[1]
        if key == "highlights":
            scope = next((k for k, pairs in EXTRA.items() if pairs.get(ident) == target), None)
        else:
            scope = "footballers" if key == "football-extra" else key
            if target != SCOPES[scope][2]:
                scope = None
        if not scope:
            raise ValueError("Unexpected sports claim")
        if key == "football-extra" and row[1] not in FOOTBALL_SEEDS:
            raise ValueError("Unexpected football seed")
        if not valid_label(row[1]):
            counts["invalid_labels"] += 1
            continue
        labels[scope, ident, target].add(row[1])
    banks = defaultdict(list)
    held = {}
    for (scope, ident, target), names in sorted(labels.items()):
        editorial = NAMES.get(ident, ())
        if editorial and editorial[0] in names:
            label, *aliases = editorial
        elif len({normalize(n) for n in names}) == 1:
            label, aliases = min(names), []
        else:
            held[ident] = sorted(names)
            continue
        facts = {"item": ident, "property": SCOPES[scope][1], "target": target,
                 "source_labels": sorted(names), "editorial_aliases": aliases}
        if scope in PLAYERS:
            facts["instance_of"] = "Q5"
        candidate = Candidate(source.key, ident, label, tuple(aliases), facts)
        banks[question(scope)].append(candidate)
        if scope in PLAYERS:
            banks[question("players")].append(candidate)
        elif scope == "football-leagues":
            banks[question("leagues")].append(candidate)
    if not banks:
        raise ValueError("No eligible sports claims")
    counts["held_conflicts"] = len(held)
    counts["eligible_entities"] = len(labels) - len(held)
    return source, banks, {**counts, "held_labels": held}


def download(key, directory):
    if key not in RECIPES:
        raise ValueError("Unknown sports recipe")
    target = Path(directory) / (key + ".csv")
    if target.exists():
        raise FileExistsError(target)
    with TemporaryDirectory(dir=directory) as tmp:
        staging = Path(tmp) / target.name
        request = Request(url(key), headers={"User-Agent": USER_AGENT, "Accept": "text/csv"})
        with urlopen(request, timeout=90) as response:
            if response.status != 200:
                raise ValueError("Unexpected Wikidata response")
            data = response.read(MAX_RAW + 1)
        if len(data) > MAX_RAW:
            raise ValueError("Oversized sports download")
        staging.write_bytes(data)
        source, _, stats = read_snapshot(staging)
        target.hardlink_to(staging)
    return source.sha256, stats["raw_rows"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--recipe", choices=RECIPES, required=True)
    args = parser.parse_args()
    print(download(args.recipe, args.out))
