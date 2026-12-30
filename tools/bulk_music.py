"""Bounded Wikidata music credits for Global Explore. No audio or lyrics."""
import csv
import hashlib
import io
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from tools.bulk_import import Candidate, Question, Source, MAX_RAW, valid_label, snapshot_bytes
from tools.india_source_collect import ENTITY_URI, WD, USER_AGENT

SCOPES = {
    "singers": ("Q177220", "You're closing a festival. Which singer gets the last song?"),
    "composers": ("Q36834", "Your film needs a score. Name a composer, living or past."),
    "rappers": ("Q2252262", "Who takes the next verse? Name a rapper."),
    "guitarists": ("Q855091", "Pick a guitarist to play the solo."),
    "pianists": ("Q486748", "There's a grand piano on stage. Name a pianist to play it."),
    "drummers": ("Q386854", "Your band needs a beat. Name a drummer."),
    "groups": ("Q215380", "Put a musical group on your dream concert poster."),
    "genres": ("Q188451", "Choose a music genre for a midnight radio show."),
}
LIMIT = 8000


SEEDS = """Taylor Swift|Adele|Beyoncé|Arijit Singh|Shreya Ghoshal|S. P. Balasubrahmanyam|Michael Jackson|The Weeknd|Rihanna|Ed Sheeran|Lata Mangeshkar|Billie Eilish|Justin Bieber|Ariana Grande|Lady Gaga|Elvis Presley|Freddie Mercury|K. J. Yesudas|Anirudh Ravichander|A. R. Rahman|Ilaiyaraaja|Ludwig van Beethoven|Wolfgang Amadeus Mozart|Hans Zimmer|John Williams|Frédéric Chopin|Johann Sebastian Bach|Yuvan Shankar Raja|Eminem|Drake|Kendrick Lamar|Snoop Dogg|Jay-Z|Tupac Shakur|Nicki Minaj|Travis Scott|Kanye West|Jimi Hendrix|Eric Clapton|Jimmy Page|David Gilmour|Slash|Brian May|Carlos Santana|Elton John|Lang Lang|Billy Joel|Yiruma|Ringo Starr|Dave Grohl|Phil Collins|John Bonham|Travis Barker|Lars Ulrich|Queen|The Beatles|Coldplay|BTS|Blackpink|Imagine Dragons|Linkin Park|Metallica|One Direction|Nirvana|Pink Floyd|ABBA|rock music|pop music|hip hop music|jazz|blues|heavy metal|reggae|country music|Carnatic music|classical music|electronic dance music|punk rock|disco|house music|techno|soul music|funk""".split("|")


def url(key):
    if key == "highlights":
        names = " ".join(f'"{name}"@{lang}' for name in SEEDS for lang in ("en", "mul"))
        roles = " ".join("wd:" + value[0] for value in list(SCOPES.values())[:6])
        query = f"""SELECT DISTINCT ?item ?label ?kind WHERE {{
 hint:Query hint:optimizer "None".
 VALUES ?label {{ {names} }}
 ?item rdfs:label ?label.
 ?item wdt:P106|wdt:P31 ?kind.
 FILTER((?kind IN (wd:Q215380,wd:Q188451) && EXISTS {{ ?item wdt:P31 ?kind }}) ||
 (?kind IN ({roles.replace(" ", ",")}) && EXISTS {{ ?item wdt:P31 wd:Q5; wdt:P106 ?kind }}))
}} LIMIT 2000"""
        return WD + "?" + urlencode({"query": query}, quote_via=quote)

    target = SCOPES[key][0]
    claim = "wdt:P31" if key in ("groups", "genres") else "wdt:P31 wd:Q5; wdt:P106"
    query = f"""SELECT DISTINCT ?item ?label ?kind WHERE {{
 VALUES ?kind {{ wd:{target} }}
 ?item {claim} ?kind; rdfs:label ?label; wikibase:sitelinks ?links.
 FILTER(?links >= 5) FILTER(LANG(?label) IN ("en","mul"))
}} LIMIT {LIMIT}"""
    return WD + "?" + urlencode({"query": query}, quote_via=quote)


def collect(out):
    for key in (*SCOPES, "highlights"):
        try:
            with urlopen(Request(url(key), headers={"User-Agent": USER_AGENT, "Accept": "text/csv"}), timeout=80) as response:
                raw = response.read(MAX_RAW + 1)
            parse(key, raw)
            with (Path(out) / (key + ".csv")).open("xb") as file:
                file.write(raw)
            print(key, len(raw), flush=True)
        except Exception as exc:
            print(key, exc, flush=True)


ALIASES = {
    "Q108560": ("AR Rahman", "ARR", "ஏ ஆர் ரஹ்மான்"),
    "Q4765271": ("Anirudh", "அனிருத்"),
    "Q11399": ("Rock",), "Q37073": ("Pop",), "Q83440": ("Country",),
    "Q851213": ("EDM",), "Q1299": ("Beatles",), "Q36153": ("Beyonce",),
    "Q254": ("Mozart",), "Q255": ("Beethoven",), "Q1268": ("Chopin",),
    "Q5928": ("Hendrix",),
}


def parse(key, raw):
    from collections import defaultdict
    from engine.catalog import normalize
    if key not in (*SCOPES, "highlights") or len(raw) > MAX_RAW:
        raise ValueError("Unknown or oversized music snapshot")
    source = Source("wikidata-music-" + key, url(key), "Wikidata", "CC0-1.0",
                    "Wikidata structured claims. Drifted editorial variants in ledger.",
                    hashlib.sha256(raw).hexdigest())
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if next(rows, None) != ["item", "label", "kind"]:
        raise ValueError("Unexpected music header")
    labels = defaultdict(set)
    by_kind = {v[0]: k for k, v in SCOPES.items()}
    limit = 2000 if key == "highlights" else LIMIT
    for number, row in enumerate(rows, 1):
        if len(row) != 3 or number > limit:
            raise ValueError("Malformed music response")
        item, kind = ENTITY_URI.fullmatch(row[0]), ENTITY_URI.fullmatch(row[2])
        if not item or not kind or kind[1] not in by_kind:
            raise ValueError("Invalid music claim")
        scope = by_kind[kind[1]]
        if (row[1] not in SEEDS if key == "highlights" else key != scope):
            raise ValueError("Unexpected music scope")
        if valid_label(row[1]):
            labels[scope, item[1]].add(row[1])
    banks = defaultdict(list)
    held = 0
    for (scope, ident), names in sorted(labels.items()):
        if len({normalize(name) for name in names}) > 1:
            held += 1
            continue
        kind, prompt = SCOPES[scope]
        spec = Question("bulk-music-" + scope, prompt, "music",
                        "Current or historical names with the matching Wikidata classification. Partial global preview.")
        aliases = ALIASES.get(ident, ())
        facts = {"item": ident, "target": kind, "source_labels": sorted(names),
                 "property": "P31" if scope in ("genres", "groups") else "P106",
                 "editorial_aliases": list(aliases)}
        banks[spec].append(Candidate(source.key, ident, min(names), aliases, facts))
    if not banks:
        raise ValueError("No eligible music claims")
    return source, banks, {"raw_rows": number, "held_conflicts": held}


def read_snapshot(path):
    path = Path(path)
    key = path.name.removesuffix(".csv.gz")
    if path.suffix == ".csv":
        key = path.stem
    elif not path.name.endswith(".csv.gz"):
        raise ValueError("Expected CSV or CSV.GZ")
    return parse(key, snapshot_bytes(path))


if __name__ == "__main__":
    import sys
    collect(sys.argv[1])
