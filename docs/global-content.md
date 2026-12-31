# Phase 12 — Global content expansion (local Explore beta)

Daily Dive, archived challenges, existing catalog files, and measured rarity data
are unchanged. The beta launcher attaches the new banks at runtime to the
separate Explore catalog, including an existing cached beta. Science and Animals
& Nature expansions are shared with Regional; other additions are Global only.
New themes are Words & Language, Gaming, and Literature & Fiction.

The target is 50 ordinary questions per theme (not counting existing derived
challenges). Today's ranked prompts remain excluded from Explore. This is a
**beta starter bank**, not a claim of exhaustive recognition or human-reviewed
coverage. All sources are independently collected, not another game.

## Provenance and generation

- Princeton WordNet 3.0: lexical constraints and source synset descendants;
  exact synset IDs, source roots and archive SHA-256 retained. License:
  [Princeton WordNet](https://wordnet.princeton.edu/license-and-commercial-use),
  bundled in `docs/licenses/princeton-wordnet-3.0.txt`. WordNet is a dated
  lexical resource, not a modern exhaustive taxonomy. Synonyms come from
  the same synset; collisions are removed.
- GeoNames cities15000: [CC BY 4.0](https://www.geonames.org/export/),
  country code, latitude, elevation, population, GeoNames record ID. The
  gazetteer is not exhaustive of small towns.
- Project Gutenberg [offline catalog](https://www.gutenberg.org/ebooks/offline_catalogs.html):
  factual title, ebook ID and exact subjects/bookshelves only. No texts,
  covers, quotations or other literary content copied; contributed metadata
  is dedicated to the public domain (see
  [policy](https://www.gutenberg.org/policy/privacy_policy.html)).
- Wikidata [CC0 structured data](https://www.wikidata.org/wiki/Wikidata:Licensing):
  direct verified root label and explicit property assertion; QIDs, SPARQL,
  result hashes and limit retained. A second popularity-sorted query was used
  where available to supplement the bounded result set. No fabricated
  relationships or player frequency data. Root/property/type duplicates
  are removed. English labels only in this batch.

`data/global-content/manifest.json` pins the compressed extracted records
(in numbered parts), source metadata and counts. The record format is
`[source identity, canonical name, collision-free source synonyms, familiarity signal]`.
WordNet tag counts/sense counts, GeoNames population and available Wikidata
sitelinks are estimates of familiarity, not measured rarity. Unsupported
signals use normal starter scoring, not manufactured probabilities. Every
bank is provisional; word lists use a single-word input guard.

To regenerate from downloaded snapshots:

    python -m tools.build_global_content /path/to/phase12-source-folder

Folder inputs: WordNet 3.0 `wordnet.zip` (Princeton distribution),
GeoNames `cities15000.zip`, Gutenberg `pg_catalog.csv`, and one
`simple/<name>.json` per reviewed scope in
`tools/global_content_wikidata.tsv`. Optional `popular/<name>.json` supplies
independently fetched sitelink-count rows. Exact novel query root labels and
source membership assertions are recorded in the pack, so runtime does not
need live internet. Live sources may have changed since this snapshot and
a regeneration must be reviewed before replacing the pinned packs.

## Known limitations

Question counts are not a recognition score. The first-pass banks are bounded
and have not received independent human accuracy or familiarity calibration.
Missing answers, aliases, false suggestions and historical spellings still
need playtesting. No unknown valid answers are granted credit automatically.
The three new theme cards use temporary original graphic treatments. This
phase does not introduce new game modes, change Daily/Archive, or complete
public-launch licensing/quality review.
