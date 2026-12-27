# Phase 7 — Regional vocabulary, geography and everyday prompts

27 December 2026. Starting main commit: `ee21624fa01ec896421d8b64313690aadb56147d`.

| Metric | Phase 6 | Phase 7 |
| --- | ---: | ---: |
| Questions | 143 | 148 |
| Ordinary prompts | 113 | 118 |
| Canonical question-answer entries | 9,434 | 10,408 |
| Alias entries | 5,347 | 5,588 |
| South Indian city/town entries | 158 | 500 |
| All-India city/town entries | 557 | 928 |

The review ledger `data/candidates/phase7-reviewed-public.csv` records 974
new canonical question-answer entries and 241 aliases. Counts are
question-scoped, not counts of unique words across all questions. Each ledger
entry has a source reference and its intended canonical ID. Automated regression
tests enforce exact acceptance in strict matching mode and reject new ambiguity
keys. Existing geo names with alternative spelling (e.g. Sircilla/Sirsilla,
Virudhunagar/Virudunagar, Sangareddy/Sangareddi) are treated as aliases instead
of separate rewards. Ambiguous Sagar/Sagara India-wide source evidence was
deferred rather than merged. New geographic names are selected by explicit
GeoNames record IDs, IN country, populated-place feature code and reviewed
state codes. This is a selective gazetteer-based review, not comprehensive
independent municipal-status verification. Some older gazetteer records use
obsolete spellings; selected municipal websites supply current spellings.

## Source attribution and scope

- **GeoNames**, [India export](https://download.geonames.org/export/dump/IN.zip)
  (CC BY 4.0, [license](https://creativecommons.org/licenses/by/4.0/)).
  Retrieved on 27 December 2026, 15,755,710 bytes, SHA-256
  `06a3eba9d86628fe0d42ab1cf1c915fe826d4a6caf6392303d8152b0ba657ba7`.
  Selected factual names and record IDs only. No coordinates, population,
  raw export, or wholesale alternate-name lists are embedded. Population values
  and corpus frequencies are not evidence of player rarity.
- **Tamil Nadu Agricultural University**, [2013 horticultural crop production
  guide](https://agritech.tnau.ac.in/ta/pdf/2013/cpg_horti_2013.pdf), particularly
  Appendix X and crop headings. Retrieved on 27 December 2026, 2,626,603 bytes,
  SHA-256 `9ce61955c2f7f04282411594fd56421a4d22c0a202fd30f0f2fdd0fdc7cc1e8d`.
  Review limited to short factual crop names and selected romanizations.
  Some source language columns contain misleading terms; ambiguous or dubious
  terms are rejected, not mass-imported. No guide prose or pdf redistributed.
- [TNAU field crop planning guide](https://www.agritech.tnau.ac.in/agriculture/pdf/LGP%20based%20crop%20planning_english.pdf)
  and [Tamil Nadu Agriculture 2024–25 policy note](https://agritech.tnau.ac.in/ta/govt_schemes_services/pdf/2024/agri_e_pn_2024_25.pdf)
  provide field and millet name evidence. Municipal, Cambridge Dictionary, and
  Good Food pages provide narrowly scoped corroboration; the registered manifest
  sources and row ledger identify each. Short factual labels only.
- Open English WordNet and the Mendeley Indian recipe dataset are reused under
  the attribution and licensing documented in [Phase 6](phase-6-public-datasets.md).
  Explicitly selected noun senses and recipe record IDs, not definitions or full
  recipes, are included.

Examples: Danimma (pomegranate), Kumbalam (ash gourd), Heerekkai (ridge gourd),
Kappakka (cassava), Arashina (turmeric), and Ragi (finger millet in the new crop
prompt). These are editorially reviewed romanizations, not comprehensive language
support or independent native-speaker certification. Existing canonical IDs and
estimates are preserved: 137 unchanged questions have identical fingerprints,
and six expanded questions have incremented versions with matching estimate
snapshots. Historical published challenges continue to use their saved data.

## Five new ordinary prompts

Cake types, fabrics, indoor rooms, paper types, and crops grown in South India.
Each has all five provisional tiers and at least two Trench choices. Recognizable
answers are not assigned top rarity merely because they were absent from a
previous dataset. New crops and garment/fabric/stationery/paper/room/furniture
topics avoid competing with closely related prompts in the same dive.

A 365-day reference rotation from 2026-12-27 used all 118 ordinary prompts,
with no consecutive or seven-day cooldown repeats, at most one editorially
challenging prompt per dive, and a 700-point estimated ceiling every day.
The 4-South/1-India/2-broad mix is preserved (one broad slot is international
every fourth day). This is a simulation, not evidence of real-player enjoyment
or response frequencies.

No frontend, timer, sound effect, scoring formula, stored response count or
multiplayer behavior changes. Future work: verify regional variants with native
speakers, collect real missing-answer reports, diversify South Indian questions
beyond geography and food, and calibrate rarity on beta-player responses.
