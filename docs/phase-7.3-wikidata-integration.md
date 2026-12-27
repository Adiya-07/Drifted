# Phase 7.3 — Curated Wikidata candidate integration

## Input and scope

The eight successful user-supplied Wikidata exports contain 30,724 category records
(30,610 distinct Wikidata IDs across categories). The 16 dish seed records all
occur in the newer full dish export; neither seeds nor the superseded 1,809-row
dish export are added again. Source metadata and SHA-256 hashes are recorded in
`phase-7.3-wikidata-audit.json`; the reusable audit command is
`python -m tools.audit_wikidata_candidates /path/to/out_v2` (also accepts the
older birds.jsonl in that folder). The original large downloads remain outside
the repository.

The audit recomputes exact and romanised collision counts independently with
Drifted's current Unicode normalizer (not necessarily identical to the
collector's audit). Every promoted record has a source QID, evidence URL,
target question and explicit editorial decision in
`data/candidates/phase73-wikidata-reviewed.csv`. Wikidata structured data is
CC0; no article prose or third-party recipe text is included. The editorial
alias spellings include context-specific common names and hand-selected
transliterations, some not present verbatim in the export. They are not a
claim of native-speaker or individual live source verification.

## Integration

- 338 new answer entries and 628 new exact aliases across 27 existing prompts;
  148 total questions, 10,778 answer entries, 6,563 alias entries.
- All prior canonical IDs, aliases, scoring tiers and question wording remain.
  Affected question versions and estimate versions are incremented together.
- Existing canonical spellings are not turned into new scoring entities.
  Newly proposed normalized aliases that collide with another existing answer
  are skipped, including ambiguous keys already present in the catalog.
- Existing question scope continues to apply. Birds, mammals and fish use
  selected recognizable common species names; the export is not a species
  encyclopedia. Dishes are selected separately for breads, rice, sweets,
  snacks, breakfast, pasta, cakes and specific regional prompts; a dish's
  presence in Wikidata alone does not establish membership in a prompt.
- Generated romanisations, vague or overlapping translations, unrelated
  entities, most cultivars, salt, raw dish ingredients where prepared dishes
  are requested, and low-confidence category links remain unpromoted.
- Aliases are editor-reviewed (not comprehensively verified by native speakers).
  No automatic spelling suggestion accepts or awards points without confirmation.
- New tiers are editorial recall estimates, not inferred from Wikidata
  sitelinks; existing tiers remain untouched. The actual population-frequency
  calibration is unchanged.
- Incomplete fish extraction returned just 14 records (mainly bichirs), of
  which 10 named fish were selected. Missing reptiles, occupations, sports
  and tools exports were not imported. Plants/insects remain deferred.
- Earlier Kaggle food exports are not bulk-imported: their licensing,
  recipe-name extraction and prompt relevance require a separate review.

Daily challenges and issued archive replays retain frozen snapshots. New
practice, newly published daily challenges and eligible reconstructed archive
revisions use the updated bank. No database reset or changes to sound,
animation, interface, timer, scoring formula or multiplayer.

Remaining work: native-speaker review, more coverage for failed/weak categories,
and real-player response frequencies. A source record alone is not a
complete answer bank.
