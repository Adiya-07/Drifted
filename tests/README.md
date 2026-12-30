Run `python -m unittest discover -s tests -v` inside the repository.

The tests cover the catalog contract, every seeded canonical answer and alias, explicit ambiguity, example typos, native-language scripts, missing data and provenance. Film tests cover credit types and language/year/format filters, numeric punctuation, shared film identity, duplicate titles, missing records and duplicate credits. Discovery tests use synthetic SPARQL rows and a mocked HTTP response without requiring the live service; additional checks verify the archived candidate snapshots and review decisions. Passing these tests demonstrates consistent behavior on the supplied dataset, but is not an independent factual or linguistic audit of all titles and aliases.

Correction tests use temporary SQLite databases and copied dataset snapshots. Synthetic proposals and example.test evidence are fixtures only; nothing is published. They exercise the full local moderation and staging pipeline with stale-version, collision, scope and privacy guards.

Rarity tests exercise all tier IDs and locale packs, sample-size guards, conservative frequency bounds, canonical vote deduplication, version/fingerprint isolation, concurrency and frozen scoring. They use temporary databases and synthetic calibration observations only, never real player data.


Journal tests: `node --test tests/test_journal.mjs tests/test_browser_flow.mjs`
exercises milestone boundaries, verified rarity reward handling, repeat
unlock prevention, browser-storage persistence and malformed data, original
Canvas artwork, and surface → play → reveal → results → journal navigation.


World tests: `node --test tests/test_world.mjs tests/test_ocean.mjs` checks
all five biome boundaries, continuous light and terrain blending, seeded
and viewport-independent landmarks, rarity-independent optional sightings,
mobile/desktop Canvas drawing, and unchanged depth animation.

Phase 8.1 culture regression gate: `python -m tools.culture_benchmark check`.
The original strict matcher outputs are frozen independently of the
editorial expectations. See [Phase 8.1](../docs/phase-8.1-culture-benchmark.md)
for the corpus, diff, mutation test, and local archive audit.

Phase 8.2 shadow entity gate: `python -m tools.culture_entities check`.
The shadow catalog must equal the original catalog, including all frozen
matcher outcomes. See [Phase 8.2](../docs/phase-8.2-culture-entity-pilot.md)
for identity decisions, scope preservation, and unverified metadata.

Phase 8.3 membership gate: `python -m tools.culture_memberships check`.
Tests use synthetic decisions and verify review transitions, exclusions,
staleness, provenance, collisions, negative-control protection, and offline
preview isolation. See [Phase 8.3](../docs/phase-8.3-culture-memberships.md).

Phase 8.4 integrity gate: `python -m tools.culture_integrity check`.
Tests cover inherited table digest tampering, evidence consistency,
strict/pending alias collisions, suffix shadowing, diagnostic folds,
registered URL host restrictions and isolated reports.
See [Phase 8.4](../docs/phase-8.4-culture-integrity.md).

Phase 8.5: `python -m tools.culture_validation check` verifies the frozen
1,225-input offline diagnostic; `python -m unittest discover -s tests -p test_culture_validation.py -v`
checks classification, actual shadow comparison, archive invariance and
the explicit NO_GO gate. See [Phase 8.5](../docs/phase-8.5-culture-validation.md).

- Global Geography: `python -m unittest discover -s tests -p test_global_geo_preview.py` verifies the isolated 40-prompt source pack, matcher regression controls, global scope, and ranked-daily isolation.
- World Culture: `python -m unittest discover -s tests -p test_global_culture_preview.py` checks the 40-prompt review bank, source hashes, exact answer identity, repaired regressions, negative controls, mode isolation and unranked API playthroughs. The untouched holdout remains a diagnostic, not a passing release gate.
