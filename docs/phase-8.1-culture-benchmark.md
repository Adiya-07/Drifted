# Phase 8.1 — frozen Indian Culture regression gate

Baseline: main commit `33895a21182972347b82580ef32f81dd858c825d`.
Only benchmarking and audit infrastructure changes; no production matcher,
catalog, aliases, rarity policy, UI or rotation changes.

## Frozen corpus

- 40 prompts, 2,045 canonical answer entries, 1,897 alias entries
  (1,884 reviewed and 13 pending review).
- 4,642 distinct exact (question ID, raw string) pairs; duplicate spellings
  from different origins retain their provenance, rather than double count.
- All canonical labels and aliases, the two previous Phase 7.8 diagnostic
  probe sets, all 32 ASI source-sample candidates, handwritten controls,
  known regression spellings, and the reported Meenakshi spelling.
- Four UTF-8 JSONL shards in `tests/fixtures/culture/` are one logical
  immutable corpus, with ordered filenames, case totals, commit SHA and
  a SHA-256 checksum in `baseline.json`. Platform line endings are normalized.
- Each row separates the prior **observed** strict match stage and legacy
  ID (ordered candidate IDs for suggestions) from **expected**. Null
  expected means unadjudicated, not invalid. Diagnostic intent and source
  locators are retained as origins; ambiguous scope cases are not blindly
  promoted into ground-truth labels.
- 228 editorial controls: 54 intended valid, 174 negative/invalid.
  48 directly accepted with correct identity; 5 offered correct candidates
  requiring confirmation; 1 genuine missing answer. No negative/invalid
  direct acceptance. These are regression controls, **not independent
  estimates of recall or precision**. Previously unseen, independently
  adjudicated inputs and human playtesting remain required.
- `Kabuli Bagh Mosque Panipat` is a known wrong rejection (ASI January 2024
  inventory, page 26, item 74). Its expected legacy ID is null because the
  entity is missing, not because it is invalid. An explicit future review
  must bind the new legacy/entity ID; an unrelated match is never success.
- No private player database/log was available, and no private raw player
  submissions or identifiers are published. The Meenakshi screenshot case
  is a developer-reported regression, not a representative player sample.

## Commands

```powershell
python -m tools.culture_benchmark check
python -m tools.culture_benchmark check --report build/culture-diff.json
python -m unittest discover -s tests -p test_culture_benchmark.py -v
```

The checker exits 1 on **any** observed matching difference. Reports group
newly accepted, newly rejected, changed identity, changed suggestions,
and stage/basis changes. The baseline is never rewritten by CI; initial
freeze refuses to overwrite any existing shard or metadata. A legitimate
new answer will make the gate fail until its difference is reviewed. In
8.5 record a reason for each intended change, preserve the original
snapshot, and add a separately versioned approved expectation/diff gate.
Never regenerate the baseline to turn a regression green.

The corpus and exact comparison run on all three existing CI matrix jobs.
A mutation test deletes a canonical lookup from an actual matcher and
requires the checker to report a new rejection.

## Published archive score protection

`tools/archive_audit.py` reads an existing SQLite snapshot in read-only
mode. It checks every published daily challenge and referenced rarity
snapshot's integrity, recomputes a deterministic reward map for every
canonical answer in each frozen slot, and compares stored daily pick receipts
to recomputed rarity tiers, points, counts, estimates and calibrated game
rewards. It reports only date-level aggregates and score-map hashes, not
raw input, session or participant identifiers. It cannot recover raw
strings that the existing daily schema did not store, or prove the
historical behaviour of an earlier version of matching code.

With the server stopped or a consistent backup, run locally:

```powershell
python -m tools.archive_audit build/rarity.sqlite3
```

Do not share the database. Save the aggregate output locally before and
after migration; compare the same published challenge IDs and score-map
hashes. If no challenges are present there is no historical score evidence.
Actual archive data was unavailable here. The CI test publishes four
synthetic ten-prompt challenges covering all 40 culture prompts, freezes
2,045 canonical rewards and four picks in `archive-synthetic.json`, verifies
score and identity remain the same after a destructive live-catalog edit,
and detects a deliberately corrupted stored receipt. The fixture is
synthetic, not a real player archive; it only covers the zero-observation
editorial score case for this theme. Existing rarity and archive tests
also exercise observed votes and legacy policies. When new catalog
versions are deliberately introduced, retain the original archive baseline
rather than silently replacing its hashes.

## Next phase

Do not start migration until this gate is merged and green. Ask for an
independent labelled sample constructed without consulting the answer bank;
adjudicate ambiguous scope before adding it to a separate benchmark.
Real player input should stay local unless voluntarily shared and
explicitly reviewed/redacted; no collection or rarity calibration in 8.1.
