# Phase 13C — weak banks and frozen editorial retest

**Status: incomplete.** This iteration adds source-linked facts and repairs aliases
without changing gameplay, Daily Dive, Archive, match thresholds or rarity votes.

## Runtime audit

The actual 600-question Global Explore beta (50 questions per theme) was used,
not all packed candidates. Phase 13B had 28 open-ended banks below 20 answers.
All 28 were edited; 25 now meet that numerical threshold. There are still
three open-ended short banks: chocolate (16), poultry meat (17), clock (19).
Four small bounded geography banks are intentionally not padded.

| Metric | Phase 13B | Phase 13C |
|---|---:|---:|
| Active prompts | 600 | 600 |
| Canonical memberships | 582,092 | 582,287 |
| Open-ended banks under 20 | 28 | 3 |
| All banks under 20 | 32 | 7 |
| Audit structural issues | 0 | 0 |

The overlay adds 224 memberships and removes 29, with 82 additional source
records across 34 questions. These are factual labels/relationships, not copied
artwork, films, games, or source prose. Structural validation is not independent
semantic certification. Short banks were not padded with arbitrary variants or
unsupported entries. Chocolate/poultry in particular have ambiguous category
boundaries; leave them short until better sources/scope review.

Nature, Everyday Life, Gaming and Cinema were prioritized: correct common names
and taxonomic memberships, pencil/pleated/maxi skirts, brush spelling, atomic
clocks, NES Zelda, Sega Genesis/Mega Drive, Studio Ghibli films, and removal
of unsupported memberships such as flying carpet, generic bolt and drone.
Other small banks were expanded with source-linked terminology.

## Frozen evaluation (not player accuracy)

`tests/fixtures/global_phase13c_holdout.json` was authored and frozen before
overlay repairs, using active prompt text and excluding question IDs in the
five older fixtures. Its initial description says thirty prompts, but actual
enumeration establishes **31 prompts, 310 probes (155 positive, 155 negative)**.
The bytes remain unchanged to preserve the freeze.

SHA-256: `4a28b992d77086369f75817a063d73bc365439a4712a59dbe003fcfc8509d21d`

The same pre-repair fixture was measured against the Phase 13B baseline and
retained for the post-repair run. The repair work targeted the structural audit
and earlier Phase 13B diagnostic misses rather than the new fixture's individual
results. This is a disjoint editorial holdout, **not an independent human
benchmark**. Expectation labels may themselves require human adjudication.
No inactive prompts were excluded. Recognition counts only exact expected
canonical identity or correct advisory suggestion.

| Fixture | Before | After | Direct false accepts |
|---|---:|---:|---:|
| 13C pre-repair holdout | 114/155 (73.55%) | 119/155 (76.77%) | 0/155 |
| 13B now-repaired regression (active subset) | 61/76 (80.26%) | 76/76 (100%) | 0/76 |
| Original 13 fresh, now regression (active subset) | 67/69 (97.10%) | 67/69 (97.10%) | 0/69 |

The fresh post-repair outcomes consist of 119 direct expected identities, 22
not found, 10 direct identity reviews, 4 other-suggestion reviews, and zero
correct advisory suggestions. Of 155 negative probes, one produced an advisory
suggestion and 154 were rejected; no negative probe was directly accepted.
This does not prove zero false accepts outside the test.

| Theme | Before | After | Positive probes |
|---|---:|---:|---:|
| Cinema | 90% | 90% | 20 |
| Culture | 20% | 20% | 10 |
| Food | 100% | 100% | 10 |
| Gaming | 85% | 85% | 20 |
| Geography | 100% | 100% | 5 |
| Language | 90% | 90% | 10 |
| Lifestyle | 45% | 65% | 20 |
| Literature | 80% | 80% | 10 |
| Music | 70% | 70% | 10 |
| Nature | 75% | 80% | 20 |
| Science | 80% | 80% | 10 |
| Sports | 60% | 60% | 10 |

Samples per theme are small. The remaining problem is recognition across the
whole pool, not just bank sizes. A later repair cycle must use a **new** fixture
or a private independently labeled human set; this frozen fixture becomes a
regression after publication and inspection.

## Voluntary real-player collection

No real participant receipts are present in this workspace. API smoke tests
and programmatic unit tests are not players. The private collector now offers
a frozen weak-bank cohort and randomized balanced selection across the four
priority themes. Answers are recorded with question fingerprints and anonymous
participant IDs, without showing acceptance feedback. The files are gitignored.
Rarity scores are not modified.

On a built beta:

    python -m tools.global_playtest collect --focus weak --limit 12
    python -m tools.global_playtest collect --focus priority --limit 12
    python -m tools.global_playtest summarize

Recruit willing volunteers, ask them for the first answer that comes to mind
without searching, and allow skips. Collect a minimum of 10 valid responses
per weak prompt as an initial diagnostic (280 responses across the frozen
cohort), not a representative population estimate. More participants and
theme-balanced coverage are needed for calibrated rarity. Have an independent
reviewer label valid/invalid/unresolved raw responses with consent, and freeze
them against a named catalog version before further edits. The local summary
is acceptance/unresolved counts, not verified accuracy.

## Reproduce

    python -m tools.global_audit --out build/reliability/phase13c-audit.json
    python -m tools.global_coverage --phase13c-holdout --beta-data build/beta/data --out build/reliability/phase13c-after.json
    python -m tools.global_coverage --phase13b-holdout --beta-data build/beta/data
    python -m tools.global_runtime_smoke
    python -m unittest tests.test_phase13c tests.test_phase13b tests.test_phase13 tests.test_global_coverage tests.test_global_content

The API smoke run completed 84 isolated dives (49 distinct prompts per theme)
and 20 known-answer/no-false-accept checks. The full repository suite was not
rerun in the Phase 13C iteration. Do not declare Phase 13 complete until the
95% recognition target is met on an independently labeled untouched benchmark
and supported by real-player data.
