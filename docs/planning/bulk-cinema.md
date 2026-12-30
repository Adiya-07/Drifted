# Global Cinema — evidence-backed bulk import

**Review only.** The new adapter imports independently licensed Wikidata
structured facts into a separate, unranked Global Explore catalog. It does
not change India's film banks, published archives, scores or Daily rotation.

## Source and scope

[Wikidata structured data is CC0](https://www.wikidata.org/wiki/Wikidata:Copyright).
Use explicit film type (Q11424), English labels (editorial seeds also query language-neutral labels), genre claims (P136), film
cast membership (P161), and film direction (P57). Credits require a human
entity and an actual film witness, rather than occupation or nationality.
Genre membership is never inferred from the title. Documentary/short films
can qualify for the broad film prompt. This is a bounded partial snapshot,
not an exhaustive global filmography. Query service results can be skewed;
a 25,000-row mixed-genre query returned only drama. Targeted queries fill
other genres. A separate, small editorial seed query tests common titles and
people against the same explicit predicates; these are not an independent
holdout or a measured popularity prior. No IMDb/TMDB or competitor datasets, artwork or sound.

Each record keeps its Wikidata ID, source query and checksum, applicable
genre/credit property, and film witness(es). A film with a genre claim also
qualifies for the general film bank. Repeated credit witnesses, duplicate
source records across queries and identical normalized names are not
additional game answers. Homonymous films/people keep their separate source
IDs in the evidence ledger while sharing a game spelling within a question.
The reader checks column schema, fixed scope identifiers, conflicting
labels and row limits; it rejects query timeout traces rather than activating
a truncated response. No automatic aliases or rarity assignments are added.
A source hash pins bytes but does not authenticate arbitrary local files.

## Recorded pilot

| Question | Unique canonical spellings |
|---|---:|
| Any film | 43,690 |
| Drama film | 23,176 |
| Film actor | 6,567 |
| Comedy film | 5,914 |
| Action film | 5,817 |
| Horror film | 5,689 |
| Film director | 4,295 |
| Science-fiction film | 4,014 |

**99,162 question-answer memberships**, not 99,162 distinct entities: the same
film can be valid for several prompts. All 99,162 canonical inputs round-tripped
to the expected IDs, and all 172 pre-existing question fingerprints were
unchanged. This measures recognizability of imported inputs, not independent
answer coverage. The initial probe missed popular titles and credits; the
editorial seed pass now queries both English and language-neutral labels,
which fixes that blind spot for those checked seeds. The Godfather, The
Intouchables, Die Hard, Home Alone, The Exorcist, Titanic, Tom Cruise and
Christopher Nolan all accepted in the final matcher probes. Local practice
API checks accepted Die Hard, Tom Cruise and Christopher Nolan, and rejected
Lionel Messi for the horror-film question. All 13 focused bulk-import tests
passed. This is not a full-project CI or human validation result.

## Download and build

From the repository root, using a fresh source and preview directory:

```bash
mkdir -p build/cinema-raw
for recipe in films genres genre-comedy genre-horror genre-action credit-actor credit-director genre-science-fiction common-films common-genres common-credits; do
  python -m tools.bulk_cinema --recipe "$recipe" --out build/cinema-raw || break
done

python -m tools.bulk_import \
  --wikidata-cinema build/cinema-raw/films.csv \
  --wikidata-cinema build/cinema-raw/genres.csv \
  --wikidata-cinema build/cinema-raw/genre-comedy.csv \
  --wikidata-cinema build/cinema-raw/genre-horror.csv \
  --wikidata-cinema build/cinema-raw/genre-action.csv \
  --wikidata-cinema build/cinema-raw/credit-actor.csv \
  --wikidata-cinema build/cinema-raw/credit-director.csv \
  --wikidata-cinema build/cinema-raw/genre-science-fiction.csv \
  --wikidata-cinema build/cinema-raw/common-films.csv \
  --wikidata-cinema build/cinema-raw/common-genres.csv \
  --wikidata-cinema build/cinema-raw/common-credits.csv \
  --out build/cinema-review
```

The collector runs one bounded query, validates its full response in a
temporary directory and refuses overwrite. You may use any successfully
downloaded individual snapshot; download failures are not silently treated
as empty results. Query results may change over time; retain originals for
exact reproduction. See [pilot manifest](bulk-cinema-pilot.json) for the
actual query URLs, pinned source SHA-256 hashes, counts and exact-recognition
results from the recorded run. Use repeatable `--expect-sha256 SOURCE=HASH`
to require those bytes. Raw live snapshots and the generated preview are
local build artifacts, not committed as production data.

For the combined review with prior sources, use
`--base build/previous-review/data` (the output must be a new directory).
See [bulk import runner](bulk-import.md) for the isolated launch commands
and review gates. New questions are Global Explore only, with review-only
status. Source claims, title variations and answer scope still need human
review and independent holdout testing; actual player responses are needed
for measured rarity.

Run the scope and pipeline regression tests with:

```bash
python -m unittest discover -s tests -p 'test_bulk*.py'
```
