# Phase 13D — Global runtime recognition and blinded player review

**Status: incomplete.** This batch fixes prior diagnostic misses, but makes no
measured improvement on a separately frozen broader holdout. No gameplay,
matcher thresholds, Daily Dive, Archive, or rarity scoring changed.

## Actual runtime audit

| Metric | Phase 13C | Phase 13D |
|---|---:|---:|
| Global Explore prompts | 600 | 600 |
| Active canonical memberships | 582,287 | 582,354 |
| Open-ended banks under 20 | 3 | 2 |
| All banks under 20 | 7 | 6 |
| Structural source/label/empty-bank issues | 0 | 0 |

The overlay adds 87 memberships, removes 15, and links 58 additional source
records across 25 candidate questions (24 active; writing implements is a
packed but inactive candidate). Removing invalid and duplicate deer entries
reduced that bank before documented species were added. Clock reaches 20;
chocolate (16) and poultry meat (17) remain short pending scope review. Four
bounded geography lists remain intentionally short. Structural validation is
not semantic certification.

The review addresses the previous 13C misses: Brazilian and Chinese museums,
snooker and field hockey players, conductors, common garment and bedding
terms, film/game identities, deer and rays, and several literature, language
and science names. Provenance URLs are stored in the quality overlay; only
factual names and relationships are added. No copyrighted assets or source
prose are included.

## Broader frozen editorial evaluation

`tests/fixtures/global_phase13d_holdout.json` was frozen before data repairs
using active prompt text. It contains 360 probes (180 positive, 180 negative)
over 36 prompts, including eight legacy World Culture and two legacy Geography
prompts. The 36 IDs are disjoint from the six previous integrated editorial
fixtures; normalized question–input pairs also do not repeat the earlier
specialized Global Culture and Geography fixtures. This is **not a human
independent benchmark**: the same development agent authored the probes and
made the repairs; human adjudication of expected identities remains necessary.
Cases were not used for repairs in this cycle.

SHA-256: `c548d8eafe555f38e3ae272314169a3cd113cfa32606b3b1965e4f8063c35c63`

All 36 prompts remained active. Recognition means expected direct identity or
a correct advisory suggestion, not generic acceptance.

| Evaluation | Before | After | Direct false accepts |
|---|---:|---:|---:|
| 13D frozen broader editorial holdout | 111/180 (61.67%) | 111/180 (61.67%) | 0/180 |
| 13C now-repaired regression | 119/155 (76.77%) | 155/155 (100%) | 0/155 |
| 13B now-repaired regression, active subset | 76/76 (100%) | 76/76 (100%) | 0/76 |

Five inactive prompts are excluded from the 13B regression, as in the preceding
runtime audit. The 13D outcome is not a drop on the same questions compared
with 13C; these fixtures cover different prompts and inputs. 13D has 111 exact
direct hits, 58 not found, nine direct identity reviews, two other-suggestion
reviews, and zero correct advisory suggestions. Of 180 negative probes,
174 were rejected and six produced advisory suggestions. This does not prove
that false accepts never occur outside the sample.

| Theme | Before and after | Positive probes |
|---|---:|---:|
| Cinema | 60% | 10 |
| Culture | 52.5% | 40 |
| Food | 30% | 10 |
| Gaming | 90% | 10 |
| Geography | 80% | 10 |
| Language | 100% | 10 |
| Lifestyle | 35% | 20 |
| Literature | 80% | 10 |
| Music | 60% | 20 |
| Nature | 40% | 10 |
| Science | 100% | 10 |
| Sports | 65% | 20 |

The prior 13C Culture estimate (20%) represented two country-specific museum
questions, not all 50 Culture questions. The broader result still has small
and uneven samples. The unchanged aggregate demonstrates that repairing known
misses alone is insufficient. Prioritize systematic independent membership
review in Food, Lifestyle, Nature, and World Culture, then freeze another
benchmark before reviewing the individual 13D failures. Do not mistake a
repaired regression or a larger catalog for generalized recognition.

## Private real-player recall and independent review

No genuine voluntary player receipt was available in this workspace. The new
workflow does not simulate participants or treat HTTP playtests as people.

On a built beta:

    python -m tools.global_playtest collect --focus weak --limit 12
    python -m tools.global_playtest collect --focus reliability --limit 12
    python -m tools.global_playtest summarize
    python -m tools.global_player_review prepare

Recruit genuine volunteers (and get their explicit consent), ask for their first
answer without searching, allow skips and do not show game results. Weak focuses
on the original 28 weak banks; reliability balances Culture, Lifestyle, Sports,
and Music. Keep the local receipts and packet private; neither is committed.
A minimum of ten valid responses per weak prompt (280 total) remains an initial
diagnostic goal, not representative calibration.

An independent reviewer, with participant permission, edits the private
`local-playtests/global-review.json` without seeing matching outputs or the
answer bank. They supply a valid/invalid/uncertain verdict, identity labels for
valid answers, an evidence URL for decided rows, and attest independence.
The evaluator checks immutable fields, case coverage, current fingerprints,
duplicates and the attestation before scoring. It does not verify the factual
accuracy of external labels or the reviewer's identity. It emits only aggregate
metrics (no raw answers or participant identifiers).

    python -m tools.global_player_review evaluate

This is a way to collect and evaluate human evidence, not a completed study.
Never use synthetic test rows as player data. The full repository suite was
not rerun in this iteration.

## Reproduce

    python -m tools.global_audit --out build/reliability/phase13d-audit.json
    python -m tools.global_coverage --phase13d-holdout --beta-data build/beta/data --out build/reliability/phase13d-after.json
    python -m tools.global_coverage --phase13c-holdout --beta-data build/beta/data
    python -m tools.global_runtime_smoke
    python -m unittest tests.test_phase13d tests.test_phase13c tests.test_phase13b tests.test_phase13 tests.test_global_coverage tests.test_global_content tests.test_culture_playtest

26 targeted Python tests passed, including synthetic-only private review tests.
The isolated HTTP smoke test completed 84 dives (49 distinct prompts per theme)
and 33 known-answer/no-false-accept checks.
The 95% target must be demonstrated on untouched human-adjudicated answers,
with real-player evidence and adequate coverage, before Phase 13 can close.
