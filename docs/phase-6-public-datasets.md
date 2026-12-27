# Phase 6 — Review-first public dataset expansion

27 December 2026. Starting main commit: `400235602257a27ed1cc480adabeab23e3483a39`.
All 92 baseline Git blobs were verified byte-for-byte before edits. The source
pack was built from 12 public downloads (467,408,486 bytes), not imported as a
batch. The review was performed as an explicit editorial selection of named
concepts and aliases, with short source labels and record identifiers, source
scope review and the existing canonical catalog as constraints.

| Metric | Previous | New |
| --- | ---: | ---: |
| Questions | 135 | 143 |
| Ordinary prompts | 105 | 113 |
| Canonical question-answer entries | 8476 | 9434 |
| Alias entries | 4865 | 5347 |

Existing 64 prompts changed, plus 8 new prompts. The provenance ledger
`data/candidates/phase6-reviewed-public.csv` records 1,440 accepted additions:
958 canonical entries (including reused existing-catalog evidence and a few
source-supported common terms missed by the first extraction) and 482 aliases.
226 of those aliases have Aksharantar record evidence. Rows are question-scoped;
the same valid word may belong to multiple distinct questions, but within the
same question spelling variants must point to the same canonical ID. The source
archive had 3,149 unique primary candidate keys; only a subset was integrated.
Remaining candidates are not automatically accepted (including food101 names,
uncertain regional spellings and the proposed all-India airport prompt).
This is editorial verification with source records and scope review, not an
independent native-speaker certification of every word or a guarantee of
complete semantic coverage.

## Examples and boundaries

- Onion cutter and onion chopper resolve to the existing Vegetable chopper ID,
  not additional rarity choices. Other examples: chakli maker, tea strainer,
  idli plate, kambu murukku, keera(i) vadai, recognizable payasam/idli varieties.
- Regional spellings include baalehannu, vazhappazham, maambazham, vankaaya,
  eerulli and chaaya. Reject noisy source pairs (e.g. honey/Ghee, kovil/Shiva,
  prey/Puri), rather than accepting merely because they appeared in a corpus.
- Gendered occupational terms actor/actress and waiter/waitress share IDs.
- Generic flying disc uses the familiar name Frisbee as an alternate label;
  a brand list is not a new set of toys.
- Source title variants, vague descriptors, sensitive/out-of-scope objects,
  unsupported airport operation assertions and likely semantic duplicates
  are deferred. Distinct recognizable subtypes may count under scope, as in
  the existing catalog. Semantic near-duplicates can still require playtesting.
- The 8 new ordinary prompts have five explicit provisional tiers and at least
  two Trench-eligible valid entries apiece. No frequency from sources is used
  as observed response rarity or synthetic player votes. Existing estimates
  remain unchanged for unchanged canonical IDs. Updated questions increment
  their version and have complete matching estimate snapshots. Existing
  published questions and score receipts stay frozen.
- Rotation avoids simultaneous near-identical prompts (e.g. cheese/dairy,
  sports/equipment, household appliances/kitchen/cleaning, bags/containers).
  The 4-South/1-India/2-broad preference and cooldown behavior remain.
- No changes to sounds, rendering, timers, actual play data, or multiplayer.

## Provenance and licensing

Exact public retrieval URLs, byte lengths and SHA-256 hashes are in
[phase-6-public-source-hashes.json](phase-6-public-source-hashes.json).
No raw dataset archives, recipe prose, images or generated question dumps are
committed. Selected short names are adapted and scoped; the ledger provides
individual source record references. Source rights can still vary for underlying
third-party material; this is not a blanket rights clearance for raw archives.

- **Open English WordNet 2026** ([source](https://en-word.net/)) © Open English
  WordNet team, derived from Princeton WordNet (Princeton University). CC BY 4.0
  and Princeton WordNet license. [License](licenses/open-english-wordnet-LICENSE.md),
  [WNDB license](licenses/open-english-wordnet-WNDB_License.txt). Selected label
  and synonym adaptation; no definitions or example sentences are reproduced.
- **Kanishka Jain (2020), 6000+ Indian Food Recipes Dataset**, Mendeley Data V1,
  [DOI 10.17632/xsphgmmh7b.1](https://doi.org/10.17632/xsphgmmh7b.1), CC BY 4.0.
  Short dish names only. The republished Kaggle recipe archive contains the
  same uncompressed CSV (SHA-256 recorded for the Mendeley original); treated
  as a single source. The separate Indian Food 101 listing says "Data files
  © Original Authors"; its counts were audited but no candidates from it
  were copied into the catalog.
- **AI4Bharat Aksharantar**, [source](https://huggingface.co/datasets/ai4bharat/Aksharantar),
  mined-data packaging CC0, manual/benchmark data CC BY per the dataset card;
  underlying text rights not guaranteed. Romanizations selected by matching
  exact already-reviewed native-script seeds and then editorial filtering.
  Source split/tag/record references retained. 12,744,546 source records scanned.
- **OurAirports**, [public-domain dataset](https://ourairports.com/data/).
  Existing South India passenger-airport name/municipality aliases only, not
  independently verified current flight schedules. The all-India airport
  prompt remains deferred pending operational and geographic scope review.
- **HouseObj_VQA**, by chandrabhuma,
  [source revision](https://huggingface.co/datasets/chandrabhuma/HouseObj_VQA/tree/d2a5f98d3b0660e5c770a820f293e31df8adcae3),
  Apache-2.0 dataset metadata. [License](licenses/houseobj-Apache-2.0.txt).
  Generic object names only; no image bytes or question text copied.
- Nita Kitchenware's [onion/vegetable chopper](https://nitakitchenmart.in/products/onion-vegetable-chopper-cutter)
  demonstrates the commercial terminology, not product endorsement.
  Barilla's [Fusilli reference](https://www.barilla.com/en-gb/products/pasta/classic-blue-box/fusilli-no-98)
  confirms the named pasta shape. Some familiar cheese and household appliance
  names reuse source IDs already registered in the existing catalog.
- CC BY 4.0 [license text](https://creativecommons.org/licenses/by/4.0/legalcode).

## Verification

```
python -m engine build
python -m engine audit
python -m unittest discover -s tests -v
python -m tools.audit_rotation --start 2026-12-27 --days 365
node --test tests/test_frontend.mjs tests/test_browser_flow.mjs tests/test_ocean.mjs tests/test_journal.mjs tests/test_world.mjs tests/test_sound.mjs
```

The new regression suite asserts direct matching of every edited label, valid
provenance, stable aliases, selected rejected examples and tier coverage.
These checks are not a real-device or native-speaker playtest. Next work:
review deferred candidates, add coverage from real missing-answer reports,
extend regional bilingual dictionaries, then calibrate based on live players.
