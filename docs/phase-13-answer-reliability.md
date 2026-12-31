# Phase 13 — Global answer reliability and replayability

## Status: engineering pass; quality gate remains open

This phase retains the 600 ordinary Global Explore questions (50 per theme).
It does not promote any Global content into ranked Daily Dive or alter archive
snapshots. The current beta has 581,923 canonical question–answer memberships,
not that many unique entities. Rarity remains provisional.

### Implemented

- 35 source-backed answer additions and targeted alias/identity repairs in
  `data/global-content/quality-review.json`. Each repair has a recorded source.
  A small number of overly broad or ambiguous legacy aliases are removed.
  Updated question versions isolate old receipts.
- Advisory accent correction and numbered-title checks in Global Explore:
  a typo in Portal 2 can suggest the correct title, but Portal 3 cannot silently
  resolve to Portal 2. Suggestions still require confirmation. Daily matching
  is unchanged.
- Family-aware selection balances repetitive templates among equally fresh
  questions without sacrificing the existing rotation. This cannot substitute
  for writing more genuinely different questions.
- A structural catalog audit checks answer counts, source identifiers, label
  collisions and repetitive prompt families. There are 46 banks with fewer
  than 20 answers. The audit found no structural violations; it does not verify
  whether every imported entity is factually eligible.
- A bounded Wikidata candidate collector adds subclass paths to existing
  pinned query scopes, retains the actual type and relation, and writes
  review-only candidates and a raw response snapshot. A three-row live
  gymnastics query succeeded; the other query plans have offline checks,
  not a full live fetch. A wider relationship is not proof of eligibility.
- A private first-answer recall collector and aggregate report designed for
  voluntary playtesting. No participant responses were collected in this
  phase and no measured rarity was generated.

### Testing and release gate

The earlier repaired diagnostic and two earlier fixtures are regression
tests, not independent evidence of quality. The new 24-question diagnostic
spans the 12 themes and was authored after the repairs; the runtime beta
excludes one Spanish-language film prompt due to the existing pool selection.
The scripts explicitly report such exclusions. The fresh tests expose
missing commonplace answers and insufficient type/relationship coverage
(particularly sports, gaming, food and museum questions).

| Diagnostic | Correct recognition | Negative direct accepts |
| --- | ---: | ---: |
| Repaired 36-question regression | 141/141 (100%) | 0/111 |
| Fresh packed candidate view | 49/72 (68.06%) | 0/72 |
| Fresh actual beta pool (23 active prompts) | 46/69 (66.67%) | 0/69 |

Some invalid inputs still produce advisory suggestions. The fresh beta
recognition is far below the release target.

Targets for release: at least 95% overall recognition, 90% per question,
99% negative rejection, and 100% obvious controls on a separately labelled
independent test with reasonable sample sizes. The small editorial diagnostic
is not that test. Recognition includes correct advisory suggestions; a
suggestion alone never earns score. The private playtest should gather real
first answers, review the unresolved and mistaken identities, then calibrate
rarity separately. Do not infer popularity from entity counts or sitelinks.

An isolated API smoke run exercised 84 seven-question dives (seven per theme),
with no repeated prompt across those seven dives within each theme, and nine
answer checks. This is not a real-browser or multi-device playtest.

## Local commands

Launch the beta from the repository root:

```sh
python -m tools.explore_beta
```

Open http://127.0.0.1:8000 in a browser. Once the beta build exists, run:

```sh
python -m tools.global_audit --out build/global-audit.json
python -m tools.global_coverage --phase13-fresh --beta-data build/beta/data --out build/global-fresh.json
python -m unittest discover -s tests -p 'test_phase13.py' -v
```

Inspect a query plan without accessing the network:

```sh
python -m tools.global_candidate_queries --list
python -m tools.global_candidate_queries --question global12-sports-sports-gymnastics
```

Optional bounded live candidate fetch, replace the example contact with a
real contact. Do not send queries from the player-facing runtime.

```sh
python -m tools.global_candidate_queries --question global12-sports-sports-gymnastics --limit 100 --fetch --contact you@example.com --out build/candidates/gymnastics.json
```

Review both source type and actual relationship, deduplicate by source ID and
canonical identity, and add verified records through the existing reviewed
catalog overlay. No automatic bulk activation is performed by this collector.
Repeated queries should use different output paths.

Private voluntary first-answer playtest (one participant per collect run):

```sh
python -m tools.global_playtest collect --theme sports --limit 12
python -m tools.global_playtest summarize
```

The default private directory is gitignored. Do not commit raw receipts.
Aggregated accepted/unresolved counts are diagnostic signals, not certified
accuracy scores or player-measured rarity. No account credentials are needed.

## Next

Review broader athlete, media, museum and food sources, expand the small
banks using bounded evidence-bearing imports, add genuinely varied prompts,
and commission a new untouched human-reviewed benchmark. Keep Daily and
Archive stable; defer multiplayer survival and public activation until
reliability and real playtesting support them.

**Follow-up:** [Phase 13B — verified bank expansion and untouched retest](phase-13b-bank-expansion.md)
continues this work; the quality gate is still open.
