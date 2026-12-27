# Phase 7.6 — Theme-by-theme answer coverage

## Target and scope

The nine existing Explore themes should each reach 40 distinct, playable
prompts (360 total): Food & drink, Cinema & TV, Music, Geography, Animals &
nature, Sports, Science, Everyday life, Indian culture. No arbitrary quotas
on entities per prompt: a finite category should be complete, while broad
categories need strong real-world coverage. Do not count minor rewordings
of a prompt as new content. Do not force five rarity bands onto tiny answer
sets; review whether such questions belong in normal rarity play.

Start with Indian culture. Do not expand another theme until this one is
quality-gated. Existing snapshots and answer IDs remain unchanged; imports
are reviewed before adding question-scoped entries or aliases.

## Indian culture inventory (main, 27 December 2026)

| Prompt ID | Canonical entries | All aliases (including provisional) |
| --- | ---: | ---: |
| casual-indian-festivals | 77 | 58 |
| culture-classical-dance | 8 | 5 |
| culture-harvest-festivals | 6 | 10 |
| p4-indian-dances | 93 | 12 |
| p4-indian-garments | 57 | 21 |
| p4-indian-languages | 49 | 13 |
| p41-india-deities | 93 | 48 |
| p41-india-monuments | 122 | 18 |
| p41-south-dances | 58 | 13 |
| p41-south-festivals | 56 | 61 |
| p41-south-sarees | 25 | 7 |
| p41-south-temples | 66 | 54 |
| p42-south-crafts | 41 | 40 |
| p42-south-forts | 27 | 39 |
| religion-tamil-temples | 20 | 48 |
| religion-vishnu-avatars | 11 | 15 |
| **Total** | **809** | **462** |

These are prompt-specific counts, not distinct entities or coverage
percentages. A temple can legitimately occur in two differently scoped
questions. The 24 additional prompts are a net target, not a commitment
to retain every existing prompt unchanged.

## Acquisition

Start from source-backed entity lists, not generated trivia questions.

| Source | Use | Input |
| --- | --- | --- |
| [ASI list of centrally protected monuments and sites, January 2024](https://asi.nic.in/admin/whatsnew/download/585) | Existing fort and monument prompts; candidate temples and additional monument categories | Original PDF; verify monument type and state, not every site is an eligible standalone monument |
| [IP India registered geographical indications](https://ipindia.gov.in/geographical-indications-track-application-list-of-registered-geographical-indications-and-authorised-users-part-a-register-list-of-registered-gi-of-india) | Sarees, textiles, crafts; candidates for pottery, embroidery, painting traditions | State-wise registered GI PDF; filter non-craft entries and duplicates |
| [Census C-16 mother tongue, India, 2011](https://censusindia.gov.in/nada/index.php/catalog/10191) | Existing mother-tongue prompt | Original XLSX; distinguish language and mother-tongue rows from totals, check scope; dated census |
| [Tamil Nadu HR&CE temple directory](https://hrce.tn.gov.in/hrcehome/temple_list.php) | Tamil Nadu temple prompts | Query official records; bulk export not established |
| [CCRT performing arts](https://ccrtindia.gov.in/789-2/) | Indian dance traditions | Official reference; use regional cultural sources for additional candidates |
| [Wikidata structured data](https://www.wikidata.org/wiki/Wikidata:Licensing) | Cross-reference identity and multilingual labels | CC0 candidate data; validate category membership and each new alias |

First request only the three downloadable documents (ASI, GI, Census) from
the operator if original files cannot be retrieved here. Preserve filenames,
source URLs, access dates and SHA-256 hashes. Check source-specific reuse
terms before distribution. Extract factual names and relationships, not
descriptive passages or illustrations. No indiscriminate bulk imports.
No popularity claims based on Wikidata sitelinks.

## Review and quality gate

1. Filter candidates to the precise question scope; consolidate duplicate
   names and aliases under stable entity IDs per question. Review related
   prompts together, rather than collecting the same entities twice.
2. Review English spellings, colloquial romanisations, and relevant
   Tamil/Malayalam/Telugu/Kannada native names. Unverified generated forms
   stay outside live acceptance. Shared or ambiguous names need explicit
   disambiguation; never grant extra rarity for a spelling variant.
3. Build independent human/source-authored probes before inspecting the
   answer bank: at least 20 distinct valid entity/input cases per question
   (or all entities for smaller finite categories), and at least 10
   plausible incorrect cases. Include ordinary names, regional names,
   typos and category-boundary near misses. Multiple spellings of one
   entity must not inflate entity coverage. Record expected canonical
   identity and source; measure exact acceptance and correct confirmation
   separately. A correct explicit suggestion counts toward recognition,
   not direct acceptance. Wrong suggestions are separately flagged.
4. Require 100% recognition of designated obvious answers, at least 95%
   valid recognition across the theme and 90% per prompt, and at least
   99% of negative probes not accepted. Require all existing reported
   regression cases to pass. These are release targets on a held-out
   probe set, not guarantees of population-wide accuracy. For 40 broad
   prompts the initial benchmark is 800 valid and 400 invalid inputs;
   finite prompts may need fewer valid entities plus alias probes.
5. Verify playable provisional rarity within scope; calibrate using real
   player submissions rather than word length or Wikipedia popularity.
   Use Explore for player testing. Build/audit catalog and pass regression
   tests before merging. Repeat until the gate is met; then move to Food
   & drink.

This phase starts with the suffix-aware suggestion regression only. No
new answer bank rows, prompts, rarity scores, or source downloads have
been integrated by this patch. Neither theme coverage nor the 40-prompt
target is complete.
