# Phase 5.1 — answer coverage, not generated trivia volume

## Candidate packs

The five supplied ZIPs contain 688 named records and 17,000 multiple-choice question rows. Every record is marked `review_required`. Only 60 rows have individual reference URLs; these are not an independent verification of every answer. The raw packs, generated MCQs, lyrics/audio and artist-credit guesses are not imported or committed. Run `python -m tools.audit_dataset_packs PATH_TO_PACKS/*.zip` to reproduce the inventory.

| Pack | Facts | Generated questions |
| --- | ---: | ---: |
| Tourism | 154 | 3500 |
| Clothing brands | 103 | 2500 |
| Clothing | 126 | 3000 |
| Cultural dances | 124 | 3000 |
| Music | 181 | 5000 |

## Published catalog additions

Four new ordinary open-ended questions: Indian hill stations, clothing brands/retailers available in India, types of trousers/shorts, and chemical elements. The element prompt uses the complete IUPAC set and supports official element symbols. Widened existing clothing, Indian garment, dance, and South Indian film composer prompts. Added question-scoped spellings for food and kitchen names; source-supported entries are reviewed, while ambiguous or uncertain mappings remain pending rather than being accepted by the live matching engine. Some examples are common synonyms already covered; duplicates are deliberately not added. Sources are recorded in the manifest; category-level references document scope, not individual verification of every name. Music names are based on credit metadata only.

The catalog grew from 131 to 135 questions (101 to 105 ordinary), 8040 to 8476 canonical answer entries, and 4646 to 4865 alias entries (including generated film aliases). All changed existing questions are versioned and receive corresponding estimate snapshots; previous published daily challenges retain their original catalog. No UI, sound, timer, player database, or multiplayer changes.

The new estimate tiers are provisional editorial recognition judgments; never use candidate source frequencies, generated distractors, or assumed player votes as observations. Every ordinary prompt still has all five attainable tier labels and at least two Trench entries. Review with actual players before adjusting the measured calibration policy. Regional aliases are selective, not comprehensive four-language support.

A 365-day reference-calendar simulation beginning 2026-12-26 selected all 105 ordinary prompts, with zero consecutive-day repeats, zero violations of the seven-day cooldown, and no more than one editorially challenging question per day. Score ceilings are all 700 in displayed points. The 4-South/1-India/2-broad rotation is retained; the South pool is still the main variety constraint. Operator-published calendars can differ.

Next: broaden accessible South Indian everyday vocabulary, check candidate brands and cultural names one-by-one, add missing aliases from actual rejection reports, then use private playtest data to calibrate rarity. Do not infer population rarity from Wikipedia, retailer directories, or Kaggle row counts.
