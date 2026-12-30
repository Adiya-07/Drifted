# Evidence-backed bulk import — pilot

**Review only.** No production catalog, published challenge, Daily rotation,
existing score, or player statistics are changed. Use a separate local
catalog and all three separate SQLite databases.

## Scale demonstrated on real source snapshots

| Question | Eligible source records | Unique canonical spellings | Active preview aliases |
|---|---:|---:|---:|
| City, town or village anywhere in the world | 31,753 | 30,046 | 6,194 |
| Single-word English noun with at least six letters | 8,917 | 7,557 | 0 |

The city extract had 34,319 rows before feature-code filtering. 1,707 records
shared a normalized name; those remain separate source records in the evidence
ledger, but score as one game spelling. 126 canonical collisions and 34
multiple-owner alias keys (per claimant) were held out. Another 349,674 untyped
alternate-name assertions were deliberately **not** imported; record IDs and
counts allow a later review against the original dump. The noun bank groups
1,360 duplicate spellings across synsets, not distinct meanings. Neither bank
is exhaustive. Lowercase WordNet vocabulary includes technical and uncommon
terms and needs human content review before release.

All 43,797 indexed canonical/alias inputs round-tripped to the expected
answer ID using the real matcher. All 172 pre-existing question fingerprints
were preserved. Local API probes accepted Coimbatore, São Paulo, Sao Paulo and
umbrella; Coimbatre offered Coimbatore for confirmation; zzxxqq was not found.
The large practice API check took approximately 0.5–1 second in this environment
(includes rebuilding the match index and score lookup; not a production load
test). A future performance improvement is caching validated question indexes.

## Independently licensed inputs

- **GeoNames**: [official data export](https://download.geonames.org/export/dump/),
  [terms and attribution](https://www.geonames.org/export/), CC BY 4.0.
  Accept the listed inhabited settlement classes (PPL, PPLC, PPLA,
  PPLA2–5 and PPLF); reject neighbourhoods, historical
  and abandoned sites. The extract also contains smaller administrative seats.
  Do not treat population or existence in the file as a measured rarity signal.
- **Open English WordNet**: [source and licence](https://github.com/globalwordnet/english-wordnet/blob/main/LICENSE.md),
  CC BY 4.0 plus the Princeton WordNet License. Preserve both notices
  (bundled in `docs/licenses/`). The lexical adapter reads noun synset members;
  it does not flatten semantic synonyms into aliases or infer membership for
  unrelated questions. It accepts lowercase alphabetic single words 6–40
  letters long from the selected domain files.

The importer uses local files supplied by the operator. Download from the
official source, retain the original bytes, and pin a SHA-256 for reproducible
runs. A digest proves that bytes match a chosen snapshot, not that an arbitrary
local file really came from its claimed publisher. Verify updated source
licences, schema and scope before using new snapshots. No competitor data,
source text definitions, audio, or images are imported.

## Run on a laptop

In the repository root (Linux/macOS bash; use `curl.exe` in PowerShell if needed):

```bash
mkdir -p build/bulk-raw
curl -fL https://download.geonames.org/export/dump/cities15000.zip -o build/bulk-raw/cities15000.zip
curl -fL https://raw.githubusercontent.com/globalwordnet/english-wordnet/main/src/yaml/noun.artifact.yaml -o build/bulk-raw/noun.artifact.yaml
curl -fL https://raw.githubusercontent.com/globalwordnet/english-wordnet/main/src/yaml/noun.food.yaml -o build/bulk-raw/noun.food.yaml
python -m pip install pyyaml
python -m tools.bulk_import --geonames build/bulk-raw/cities15000.zip --wordnet build/bulk-raw/noun.artifact.yaml --wordnet build/bulk-raw/noun.food.yaml --out build/bulk-review
```

PyYAML is optional and only required for WordNet. Either adapter may be run
alone, and `--wordnet` may be repeated for additional noun domain files.
To build atop a previously generated review catalog, pass
`--base build/previous-review/data` (choose a fresh output). It is an error
to overwrite an output or reuse an existing question ID. Existing questions
are never silently extended or changed. The explicit animal adapters documented in
[bulk-animals.md](bulk-animals.md) can expand specified existing questions only
inside a review catalog with all original answer identities preserved.

The [Global Cinema adapter](bulk-cinema.md) additionally builds large,
claim-scoped film-title and film-credit banks from CC0 Wikidata snapshots.

For the exact pilot snapshots, see [recorded manifest](bulk-import-pilot.json).
Pass `--expect-sha256 SOURCE=HASH` (repeatable) to require matching bytes;
a recent GeoNames download may legitimately differ from the recorded pilot.

### Play the isolated catalog

Linux/macOS:

```bash
TEAKADAI_DATA=build/bulk-review/data \
TEAKADAI_RARITY_DB=build/bulk-review/build/rarity.sqlite3 \
TEAKADAI_REVIEWS_DB=build/bulk-review/build/reviews.sqlite3 \
TEAKADAI_SESSIONS_DB=build/bulk-review/build/sessions.sqlite3 \
python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

PowerShell:

```powershell
$env:TEAKADAI_DATA = "build/bulk-review/data"
$env:TEAKADAI_RARITY_DB = "build/bulk-review/build/rarity.sqlite3"
$env:TEAKADAI_REVIEWS_DB = "build/bulk-review/build/reviews.sqlite3"
$env:TEAKADAI_SESSIONS_DB = "build/bulk-review/build/sessions.sqlite3"
python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Explore → Global → Geography or Everyday life (the existing theme used to
host the vocabulary pilot). Prompts are sampled within a theme. This
is an isolated test bank, not a change to the public game.

## Extend the pipeline

1. Register a licensed source snapshot (publisher, licence, attribution,
   URL and SHA-256) and define a `Question` with explicit scope.
2. Write an adapter producing `Candidate(source, record, label, aliases, facts)`
   with stable upstream record keys. Validate relevant type, geographic or
   lexical criteria *before* producing candidates. Do not feed raw names or
   use LLM-generated lists as proof of membership.
3. Call `compile_question` with the candidates and source registry. It
   deduplicates within the question, assigns stable normalized-name IDs, and
   quarantines conflicting alias claims. The result is a Drifted draft plus
   per-record ledger. Add an adapter to the runner and CLI for reuse.
4. The runner builds an isolated catalog with the existing engine, checks
   original fingerprints, guards ranked selection, verifies every new input,
   and writes an evidence JSONL file and report atomically. Automated tests
   use miniature local source fixtures and a synthetic 5,000-answer load
   fixture; CI needs no upstream requests.

The output contains `data/`, `build/`, `bulk-evidence.jsonl` and
`bulk-report.json`. Use the report and evidence ledger to inspect rejected
and accepted claims. Keep raw snapshots locally; only code, tests and the
compact real-run report are versioned. Identities represent spellings for
these prompts, not global real-world entity resolution. Different question
types may require a different identity strategy.

**Release gate:** independent scope and alias review, negative probes,
unseen positive inputs, native-language variants where applicable, player
coverage, scoring/rarity calibration and commercial attribution review.
No previous archive scores or official rarity tiers are rebuilt from source
frequency. Bulk import is now functional; production promotion remains a
separate decision.

The [Global Sports preview](bulk-sports.md) includes a checksum-pinned offline pack.
