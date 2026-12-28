# Phase 8.5 — Culture validation and activation decision

Baseline main: `85c5010d2bf928c13c5d657a28190db2defdb6ce`.
**Engineering validation complete; release decision NO_GO.** This is an
assessment of the actual entity projection and membership preview, not an
activation or a content expansion. The production catalog, matcher, scoring,
player database, snapshots, and frontend are unchanged.

## Test design and measurement limits

`tests/fixtures/culture-validation/` records a prompt-first editorial test
set and a separate source-candidate stress test, assembled before running
either matcher. The three input files and their semantic text hashes are
frozen separately from the observed results. No previously missing input was
removed after observing the results. The prompt descriptions and supplied
ASI January 2024 document were used, not the live answer index for selecting
names. The author had previous project context; this is **not a separately
blinded human-authored or adjudicated benchmark**. Expected names and
eligibility remain editorial claims, and cases may require correction.

| Group | Inputs | Novel normalized inputs vs Phase 8.1 |
| --- | ---: | ---: |
| Editorial valid candidates | 727 | 162 |
| Editorial negative controls | 400 | 314 |
| ASI source candidates | 71 | 44 |
| Regional Roman/native-script inputs | 27 | 22 |
| Total | 1,225 | 542 |

The 40 editorial rows each have ten negative controls; many are obvious
wrong-category or wrong-region examples, so 100% rejection on this mix
does not demonstrate real-world adversarial accuracy. Twelve questions
remain below the 20-positive-input floor (eight classical dances and the
11 distinct accepted Dashavatara-list forms are treated as finite sets).
The 71 ASI cases include 27 normalized inputs already known; the new
source candidates were selected manually, not randomly. Their format
points to PDF page:item (source supplied locally, PDF SHA-256
`93c6d6bd34e8cbb200dd4920e66c2390bd55e4a1048404eb338cc6dacef414d0`).
Some named structures may need additional scope/identity adjudication.
The 27 multilingual spellings are exploratory examples, not proof of
native language expertise. No player data, private files or raw source PDF
are included in the fixtures. No new source or licence approval is implied.

An accepted answer receives identity recognition credit only when its
canonical label matches a pre-authored expected name after ordinary
normalization. A correct explicit suggestion also counts for recognition,
but does not earn direct acceptance credit. Other canonical names and
suggestions are flagged for identity review: an alternate label may be
valid, or it may resolve to a different entity. The engine's own alias
mapping is not used as ground truth. This is deliberately conservative;
the optimistic ceiling assumes every identity-review result is correct.
Neither measure is a representative player recall statistic.

All "novel" counts refer to a normalized question/input pair absent from
the frozen input inventory, not necessarily a new entity. The original
golden file contains every direct canonical and alias key. Consequently
novel-input tests disproportionately stress unseen spellings and missing
entities, and should not be conflated with an average player acceptance rate.

## Outcome

| Metric | Observed |
| --- | ---: |
| Editorial positives with directly confirmed label | 491/727 |
| Editorial positives with correctly labelled explicit suggestion | 1/727 |
| Editorial positives needing identity adjudication | 104/727 |
| Editorial positives outright not found | 131/727 |
| Conservative editorial recognition | 67.68% |
| Raw positive direct acceptance (identity not adjudicated) | 77.17% |
| Optimistic recognition if every uncertain identity is correct | 81.98% |
| Editorial negative inputs not automatically accepted | 400/400 |
| Negative inputs offered unconfirmed suggestion | 1/400 |
| Designated obvious editorial controls recognized | 34/40 |
| Questions below 90% conservative recognition | 29/40 |
| Questions below 90% even at optimistic ceiling | 21/40 |
| Questions below input-count floor | 12/40 |
| ASI source candidates outright not found | 38/71 |
| ASI candidates directly label-confirmed | 22/71 |
| ASI candidates needing identity adjudication | 11/71 |
| Regional inputs recognized | 5/27 |
| Regional inputs not found | 22/27 |

There are 188 outright misses among the 228 novel positive input cases
across all three groups; one has a correct labelled suggestion and 39
have unadjudicated offers. Those augmented samples deliberately stress
coverage and are not estimates of all player's answers.

Examples (verified by the strict matcher against the actual catalog):

- Chola and Maurya are accepted, but Chola dynasty and Maurya dynasty are
  not found. All 20 dynasty-suffixed editorial inputs were rejected.
  In a separate, in-memory diagnostic, adding a question-scoped
  `dynasty` suffix produced 19 direct accepts out of 20 with no auto-accept
  on the ten distractors. Their display identities still require review.
  The change was not applied; a future prospective catalog revision must
  check all historical regression controls and new near-misses first.
- Haibat Khan Masjid Ahmedabad (ASI PDF p.19 item 12) is not found.
- St Thomas Mount Church is not found.
- மீனாட்சி அம்மன் கோவில் (Meenakshi Amman Temple) is not found.
- Kabuli Bagh Mosque Panipat remains the known failing Phase 8.1 label.
- Ajanta is already accepted as Ajanta Caves, but our pre-authored literal
  label does not exactly match the displayed name; it is in the identity
  review queue, not represented as an outright rejection.

## Compatibility and archives

The actual verified-tabular projection and current reviewed membership
preview are compared to the inherited live catalog. The empty decision
ledger makes this a lossless migration, not a coverage improvement.

- Original catalog and candidate are identical, 172/172 fingerprints.
- 2,045 original Culture memberships retained; zero staged additions.
- All 4,642 old golden cases and 1,225 new diagnostic cases have identical
  old/candidate results and identities. The legacy known failure remains
  visible rather than being reset to a passing expectation.
- Four temporary daily challenges published from old data cover all 40
  prompts. Score maps cover all 2,045 canonical reward records; four
  accepted daily receipts match the Phase 8.1 frozen audit. Reopening the
  actual candidate through the archive API yields identical replay results
  for one canonical answer in each of the 40 slots, with no changes to
  stored score maps. This is synthetic assurance, not an audit of the
  user's local database, skipped days or every possible archive input.

Real local archive data can still be audited read-only using
`python -m tools.archive_audit path/to/game.sqlite3` against a backup.
Compare its output with the earlier audit for unchanged published days.

## Reproduce and triage

```bash
python -m tools.culture_validation check
python -m tools.culture_validation check --report culture-validation-01
python -m tools.culture_validation release-gate
```

The second command writes an exclusively created local
`build/culture-validation/culture-validation-01.json` with each case,
its legacy and candidate responses, novelty annotation and review queue.
Choose a different name for repeated reports. The review queue contains
307 unresolved/sample-control rows across 34 questions (not 307 proven
missing entities); source stress and linguistic probes are included.
It groups by question and prioritizes negative auto-accepts, then outright
misses, then identity or negative-suggestion review. All queue entries
are unreviewed and no operation imports them into gameplay.

The CI `check` command fails if the frozen observed result or input
integrity changes. CI success means the experiment is reproducible,
not that answer coverage has passed. `release-gate` exits with status 1
to explicitly block activation; it is separate from the normal CI gate.
Neither command can enable the candidate or make live edits.

## Final decision and repair sequence

The pilot passes compatibility but fails the 95% recognition target even
under optimistic identity adjudication, plus the per-question and obvious
answer criteria. The test set is incomplete. Independent human review and
real player recall/rarity calibration remain missing, and 85 source
licence records are still unverified. No production migration, source
clearance, or multiplayer readiness is claimed.

1. Fix the dynasty suffix and scoped compound-name failures in a new,
   versioned candidate, not by relaxing global fuzzy acceptance.
2. Verify source-backed heritage gaps by site type and location: mosques,
   Jain sites, gurdwaras, Tamil temples, palaces and rock-cut caves.
   Review the 104 uncertain editorial identities separately from
   genuinely not-found inputs.
3. Curate high-value regional spellings with native speakers, including
   the 22 rejected cases. Do not auto-promote romanization guesses.
4. Preserve all frozen snapshots and old IDs, document intentional
   matcher differences and build a new independent reviewed sample.
   Obtain human labels, sufficient sample floors, player data and source
   clearance before re-running the activation gate.

Avoid expanding the other themes or introducing multiplayer until this
pilot meets the established quality target. Phase 8's tooling is now in
place; the content-quality release condition remains open.
