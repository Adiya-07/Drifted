# India Cinema & TV source review

2026-12-28 — 40 distinct proposed questions (15 unchanged + 25 isolated
drafts), not a release approval. All 25 new questions are specialist-only in
the isolated review catalog until independently reviewed. No live catalog,
published snapshots, matcher, or scoring changes.

## Collection

- 8 original-language film categories, 11 genres, 5 credited film roles,
  1 Indian television series category.
- Wikidata structured facts, CC0. Each row records the entity's QID, a
  film/series witness QID, three applicable best-ranked statement URIs, exact
  multilingual labels and proposed aliases, and sitelink count for sampling.
- `cinema-source-packs/summary.json` retains query text, raw response hashes,
  bounded sample sizes, label batch hashes, collection time and per-file
  checksums. Queries require explicit Indian country of origin plus
  film type and original language, genre, or named credit. The person queries
  use a bounded witness sample of actual Indian-origin films rather than
  assuming that an occupation or citizenship proves a film credit.
- 1,462 exported source records; 1,446 candidate memberships in the preview.
  Fourteen primary-label collisions and two known language-scope conflicts
  are withheld. The 2 dubbed-film exclusions are documented with their
  evidence links in the preview module; the raw source records are retained.
- Exact native and English source labels are eligible only in the unranked
  preview, excluding collisions. Alternate aliases are stored for review;
  no new Romanisation heuristics. The compatibility adapter uses the existing
  matcher alias flag solely inside the isolated copy, not as human approval.
- 9,616/9,616 seeded exact label regressions; 72 fixed wrong-input controls
  without direct false acceptance. These are not an independent coverage
  measurement or a certification of source claims. Five focused automated
  tests cover data checksum, statement ownership, scope regression, known
  labels, and isolated catalog construction.
- All 172 baseline fingerprints survive the isolated build.

## Limits and follow-up

Wikidata is incomplete and can contain inaccurate release language and genre
claims. In particular, dubbed language claims can be mistaken for original
production language; production credits and translated titles need review.
Most banks contain at most 60 sampled records (animated film has fewer). This
is a small initial review set, not enough to promise good Indian film coverage.
Neither Wikipedia sitelinks nor these sample counts are player rarity. The
existing filmography questions are not counted as new and still require
quality review. Expand common-answer coverage against independently verified
credits and official filmographies; include additional regional film traditions
and contemporary performers before release.

## Local play

From repository root, after installing requirements:

```bash
python -m tools.india_cinema_preview --summary
python -m tools.india_cinema_preview --list
python -m tools.india_cinema_preview --count 7
python -m tools.india_cinema_preview --question india-films-tamil
```

Build an isolated browser-practice catalog (select a fresh output path):

```bash
python -m tools.india_cinema_preview --shadow-out build/cinema-review
```

Use the existing isolated review API options in the Food/Geography instructions
with the generated data and SQLite paths. Do not replace the live `data/`
directory. The terminal preview never writes daily votes or awards rarity.

Recollect into a fresh path (requires networking; source results may change):

```bash
python -m tools.india_cinema_collect --out /tmp/drifted-cinema-new --limit 60
```

Review any new source output before replacing the checked-in ledger.
