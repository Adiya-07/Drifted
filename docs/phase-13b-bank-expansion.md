# Phase 13B — Verified bank expansion and untouched retest

Status: **quality gate still open**. No new gameplay or ranked Daily/Archive
content was added. This is an extension of the engineering pass in
[Phase 13](phase-13-answer-reliability.md), based on PR #43 head
`411aaf5ced5fd89eaa6b3cd30c690c4d87e97d37`.

## What changed

The Global overlay contains 187 additional question–answer memberships and
18 removed memberships (169 net), across 30 changed banks. New entries
come from 53 recorded factual sources, including NOAA Fisheries, Monterey
Bay Aquarium, Audubon, UC IPM, Nintendo, PlayStation, Blizzard, the
official gymnastics results, UCI, government museum directories and
published culinary references. No copyrighted source passages or media
were copied, and no candidate is automatically activated. The existing
pinned source packs are unchanged. Existing identity IDs are preserved;
reviewed aliases and corrected names refer to the same answer. For
example, the existing Casals identity now recognizes Pablo Casals as well
as Pau Casals with evidence from the foundation. Changed bank versions
are bumped once; source identifiers for new evidence are attached to the
affected identities and to the prompt.

Broader coverage includes breakfast, salad/dressing, sandwiches, console
platforms, dolphin, octopus/squid, ant, ray and parrot names, gymnastics
and cycling competitors, and museums. The review also removed clearly
invalid or duplicate memberships: beluga and porpoise in the dolphin
prompt; cuisine labels in the cooking-method prompt; drying oil in the
edible-oil prompt; and duplicate blue/bleu cheese dressing rows. It
removes misleading aliases, e.g. plain "dog" for frankfurter.

The audit distinguishes four bounded geography lists from other small
banks. These still count as small, but are not targets for arbitrary
padding. Bounded does not mean independently verified exhaustive.

| Actual beta inventory | Before | After |
| --- | ---: | ---: |
| Global themes | 12 | 12 |
| Ordinary Global questions | 600 | 600 |
| Canonical question–answer memberships | 581,923 | 582,092 |
| Banks under 20 | 46 | 32 |
| Open-ended banks under 20 | 42 | 28 |
| Structural audit issues | 0 | 0 |

The audit measures structural integrity, not the factual eligibility of
every inherited row. Many source banks still need semantic review.

## Independent-of-repair diagnostic

A new 24-prompt, 189-case editorial fixture was authored using prompt text
only, before the overlay changes and before inspecting those answer banks.
It is disjoint by question ID from the four previous packed Global
fixtures. Its SHA-256 digest is pinned by a test and LF checkout policy.
The pre-repair actual beta result was recorded before changing the overlay.
Neither individual new-holdout failures nor its expected answers were used
to repair the overlay; source reviews targeted small banks and the previous
diagnostic misses. The new fixture is an untouched editorial diagnostic,
not an independent human-authored or statistically representative study.

Five prompts in the new fixture are not active in the 600-question beta:
Germany/Japan museums, Gutenberg sonnets/vampires, and harpists.
They are explicitly excluded; 19 prompts remain, with 76 positives and 76
negatives. The earlier Phase 13 fixture excludes its one inactive Spanish
film prompt as before. The strict metric compares returned canonical labels
against expected labels, and does not automatically count unexpected
canonical labels merely because the input was accepted.

| Diagnostic (actual beta) | Before | After |
| --- | ---: | ---: |
| Previous Phase 13 diagnostic, now repair regression | 46/69 (66.67%) | 67/69 (97.10%) |
| New frozen Phase 13B diagnostic | 51/76 (67.11%) | 61/76 (80.26%) |
| New negative direct accepts | 0/76 | 0/76 |
| New negatives with advisory suggestions | 3/76 | 3/76 |

The new diagnostic still has 12 not-found cases and three direct identity
reviews (the latter involve alternate canonical names). The earlier
regression's two identity reviews are four-poster bed/four-poster and
Pablo/Pau Casals; both are accepted aliases. These are retained as strict
label misses in the reported totals rather than changing the holdout.
Advisory suggestions never score without confirmation.

Earlier 36-question and 12-question Global holdouts remain at 108/108
and 36/36 recognition in the actual pool, with zero direct negative
accepts. The repaired Phase 13 regression has 113/113 recognition across
its active prompts. Only 11 of the 19 active new prompts reach 90% on this small test. The new diagnostic has far too few cases per question
to certify a 90% per-question threshold. This fixture is no longer to
be used as a fresh benchmark once its misses are reviewed.

## Implementation checks

The isolated HTTP smoke passed 84 dives (seven per theme), 49 distinct
prompts per theme, and 11 positive/negative regression checks. All 77
JavaScript tests passed. All five new targeted Python tests passed, and a later 22-test targeted suite covering Phase 13/13B, Global content/coverage and frontend checks passed.
The smoke tool uses private temporary databases and synthetic rate limits,
not live participant data. It does not replace a real browser playtest.

A stale frontend test failed on the unmodified PR because it only expected
nine atlas-art themes while the app already has twelve themes. The test
now checks the three existing CSS illustrations in addition to the nine
atlas tiles; the targeted rerun passed. No styling was changed.

## Repeat locally

First start the beta if not built:
```sh
python -m tools.explore_beta
```

In another terminal:
```sh
python -m tools.global_audit --out build/global-audit.json
python -m tools.global_coverage --phase13-fresh --beta-data build/beta/data --out build/phase13-regression.json
python -m tools.global_coverage --phase13b-holdout --beta-data build/beta/data --out build/phase13b-holdout.json
python -m unittest discover -s tests -p 'test_phase13b.py' -v
python -m tools.global_runtime_smoke
```

The coverage report now includes per-question counts. It still does not
claim to enforce release readiness. A separately human-reviewed benchmark,
including obvious controls and real first-answer recall, is required to
measure the 95% overall / 90% per question / 99% negative rejection /
100% obvious answer gate. Do not tune directly against a frozen holdout
and relabel it as independent. Do not calibrate rarity from these probes.

## Next

Expand remaining 28 open-ended small banks (particularly lifestyle,
food, language, and music) with additional independent source lists
and review the twelve not-found cases as a new regression set. The next
diagnostic must cover previously untouched **active** prompts and use
a larger sample per question. Continue collecting private, voluntary
real-player responses. No multiplayer or major gameplay additions until
answer reliability passes the release gate.
