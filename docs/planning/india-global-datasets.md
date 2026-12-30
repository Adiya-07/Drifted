# Drifted — India-first data acquisition and mode roadmap

Planning baseline: main `550236891f7addd0145953a918a4543853a83417` (2026-12-28). This proposal and companion CSV are editorial planning artifacts, not changes to the live catalog or its release decision.

## Product direction

- **Daily Dive:** general-knowledge prompts people can understand immediately. Same fixed seven-question draw for all players of the same mode/date, balanced across themes but with no forced India-specific quota. Avoid random per-player draws for a ranked daily.
- **India / Regional:** choose India for accessible India-specific questions. Include all regions and languages, not South India alone. Keep specialist filmographies and other narrow prompts in optional Explore.
- **Global:** use worldwide categories, which include India when an answer fits; broad India-specific prompts may also appear in Global, but no mandatory Indian focus.
- **Explore:** two clearly identified pools (India and Global), each grouped by theme. Specialist prompts are opt-in, not discarded.
- Do not rewrite published snapshots, historical scores, or answer IDs. When mode separation is implemented, version the selection policy and namespace any ranked daily challenges, streaks and observations by mode. Keep practice unranked and separate from actual player frequencies. Clarify the precise daily-mode UX before changing routing.

## Current inventory and targets

The companion [inventory](india-global-inventory.csv) covers all 172 existing question IDs. Scope was assigned editorially from prompt wording and scope metadata. Historical `General` fields sometimes conceal an explicitly Indian prompt; the men's T20 World Cup prompt is worldwide despite its stored India scope. Four legacy composer filmographies belong to Music. Religion is part of Culture. These are provisional counts, not claims that any prompt has passed coverage or playability review.

| Theme | Existing total | India-specific candidates | More needed for 40 |
| --- | ---: | ---: | ---: |
| Indian culture | 40 | 40 | 0 |
| Food & drink | 31 | 16 | 24 |
| Geography | 23 | 19 | 21 |
| Cinema & TV | 18 | 15 | 25 |
| Music | 12 | 10 | 30 |
| Animals & nature (shared) | 13 | 2 | — |
| Sports | 5 | 3 | 37 |
| Science (shared) | 2 | 0 | — |
| Everyday life | 28 | 4 | 36 |
| **Total** | **172** | **109 (107 in quota)** | **173** |

**Updated product scope (Adiya, 2026-12-28):** Science and Animals & nature remain common, shared themes for both modes; they are excluded from the India-specific quota. Target 40–50 distinct India prompts per each of seven themes (280–350 total). The 107 existing India candidates in those seven themes leave 173 net additional prompts to reach 280 if they all survive quality review. The inventory preserves all existing questions as historical data; India-specific Nature candidates remain eligible for editorial review without being required to reach the regional quota. This is an inventory goal, NOT a reason to retain a bad question, add overlapping duplicates, or force narrow trivia into ranked mode. Small finite answer sets need special consideration; the inventory labels filmographies, single-year film prompts and pools below 15 as provisional Explore-only candidates. The remainder still need playtesting. Science and nature do not need India-specific expansion. Do not count general questions just because an Indian player can answer them.

## Acquisition method

[Krillion's creator FAQ](https://krillion.io/faq) describes combining multiple reference sources, reconciling their records, alias matching and a mixture of familiarity data and editorial rarity review. Adopt the methodology, not its proprietary selection, question sheets or assigned tiers. Our existing Phase 7.3 candidate audit, Phase 8 entity projection, review ledger and versioned scoring are a useful foundation, so do not replace them.

1. For each proposed question, write a precise eligibility rule and ordinary answers before building its answer set. Ask broad categories with an obvious starting point and enough credible rare answers.
2. Acquire factual entities from reusable structured data and primary registries. Prefer CC0/GODL/appropriate CC BY data where available. Log source URL, scope/date, exact query/file checksum, licence and attribution; an unverified source is candidate-only. Do not copy prose, photos, lyrics or recordings, nor import Krillion's answer sheets.
3. Stage by entity identity (Wikidata QID or documented authority ID), not spelling. Cross-reference a second reliable source for uncertain membership. Keep answer membership question-specific. Normalize case and separators; preserve native-script labels and verified alternate names. Flag same-label collisions, unsafe transliterations, ambiguous aliases and homonyms for review instead of auto-accepting.
4. Generate a diff against the existing version, independently review each membership/alias, and build an isolated preview. Only then promote a new catalog version, without changing frozen snapshots. Preserve all audit hashes and regenerate the relevant editorial estimates.
5. Use availability/familiarity evidence (e.g. comparable corpus frequencies where licensed and relevant) as provisional editorial hints; not invented or measured player probabilities. Native scripts and aliases map to one score-bearing identity. Do not assign rarity purely from Wikipedia page views, Wikidata sitelink counts, an LLM opinion, or initial lack of votes. Calibrate via real exact-version ranked responses after adequate observations.
6. Keep an independent test set: ordinary names, unexpected valid entities, realistic regional Roman/native-script spellings, misspellings, and plausible incorrect inputs. Fix regressions without treating repaired cases as held-out. No fuzzy match awards points unless confirmed under the established matching policy. Separate coverage, false accept rates, and rarity observations.

## Source acquisition order

Begin with sources already reviewed in Phase 7.6–7.8; retrieve only new sources that close actual gaps. All source suggestions below require specific resource scope and licence checks before use.

| Theme | First sources / source strategy | Example broad prompts to evaluate (not existing accepted lists) |
| --- | --- | --- |
| Culture | ASI protected monuments, GI Registry, Census C-16, CCRT, Sangeet Natak Akademi [awards](https://www.sangeetnatak.gov.in/award-honours/awardees), [Wikidata](https://www.wikidata.org/wiki/Wikidata:Data_access) | Indian festival, traditional Indian jewellery, Indian historic ruling dynasty |
| Food & drink | Existing dishes export, Wikidata food entities, GI registered foodstuffs, state tourism food references | Indian street food, Indian sweet made with milk, regional Indian bread |
| Geography | Official state/district registries, [Open Government Data](https://data.gov.in/), GeoNames (verify dataset terms), Wikidata place entities | Indian city, Indian river, Indian mountain range |
| Cinema & TV | Existing curated film-credit projection, Wikidata cast/film language data, National Film Awards official factual lists and verified film credits | Indian film actor, Indian film director, Indian animated film |
| Music | Sangeet Natak Akademi [music section](https://sangeetnatak.gov.in/sections/music), Wikidata artist/instrument facts, verified film award credits | Indian musical instrument, Indian playback singer, Indian music style |
| Nature | Wikidata taxon and range candidates, GBIF licensed dataset records, Wildlife Institute of India protected area registers, ICAR crop data | bird found in India, Indian national park, crop grown in India |
| Sports | Wikidata athlete/competition data, official sports federation and tournament records, official Olympic/ICC/IPL factual lists | sport played in India, Indian Olympic medalist, Indian cricketer |
| Science | [ISRO mission lists](https://www.isro.gov.in/SpacecraftMissions.html), Wikidata Indian science/technology entities, OGD and official research institution records | Indian satellite, Indian space mission, Indian scientist |
| Everyday life | Wikidata entity/item/brand facts, verified GI names and public directories; keep current local mall lists separate from broad prompts | Indian clothing brand, Indian transport system, Indian traditional household item |

Wikidata structured data is CC0 and provides a documented [SPARQL service](https://www.wikidata.org/wiki/Wikidata:SPARQL_query_service). Use constrained domain queries and candidate staging, never statement inference without supporting scope evidence. [Government Open Data License-India](https://data.gov.in/Godl) permits reuse subject to conditions for qualifying datasets; do not assume every public government page or PDF is under that licence. Some existing sources still require licence review.

## Data-first execution

Current direction: keep Culture at 40 prompts and move question expansion to Food now. Keep the unfinished Culture validation separate; do not activate the migration. Phase 8.5's 40-question catalog is a NO_GO for migration; the 307-case repair queue, source licensing, independent human judgment, and representative player calibration remain unresolved. Begin with outright missing common inputs and question-specific aliases (including dynasty suffixes and regional native spellings), then source-backed missing monuments and other entities. Group overlaps to avoid duplicate research; re-test each source-bounded batch without changing the live version. The 67.68% editorial recognition result is a conservative diagnostic and not a live-player accuracy measurement. Keep the 95% overall / 90% per-question, 100% designated obvious, 99% negative-rejection targets and frozen regressions, with a fresh benchmark.

Progress through Food, Geography, Cinema/TV, Music, Sports and Everyday life, while retaining the independent Culture repair and release gate. Science and Animals & nature use a shared pool, excluded from the new India-specific quota. Each theme gets a question inventory, source packs with verified permissions, candidate review, fresh coverage diagnostic and playtest before enabling it. Do not add new gameplay modes or redesign the Explore screen until the question pools and eligibility metadata are stable.

### Additional primary sources identified after the scope decision

- [Local Government Directory on OGD](https://data.gov.in/catalog/local-government-directory-lgd) gives official administrative entities and identifiers: useful for Geography, not a source for mountains/rivers without complementary data.
- [IP India GI registry](https://ipindia.gov.in/geographical-indications-track-application-list-of-registered-geographical-indications-and-authorised-users-part-a-register-list-of-registered-gi-of-india) is a finite dated source of registered products. Its food/agriculture/handicraft classifications support filtering; ordinary dishes and clothing not registered as GIs require independent coverage.
- [72nd National Film Awards official result](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2286143&lang=16&reg=5) is a structured official list of recipients and films. Verify film years, categories and role fields before deriving Cinema or Music memberships.
- Sports: use official event rosters/results and domain-specific federation lists alongside Wikidata rather than inferring a player's eligibility from nationality alone.

Bulk collection and preview validation are the next engineering step. Each source registry entry must be approved for the specific use; public visibility alone is not a permission grant. Do not download all sources anew if a verified export already exists.

See [first implementation and source pack checkpoint](india-source-collection.md) for tested commands, actual collection counts and the first isolated Food preview.


## Current staged inventory (2026-12-28)

| Theme | Existing India prompts | New review prompts | Total | Remaining to 40 |
| --- | ---: | ---: | ---: | ---: |
| Culture | 40 | 0 | 40 | 0 |
| Food & drink | 16 | 25 | 41 | 0 |
| Geography | 19 | 22 | 41 | 0 |
| Cinema & TV | 15 | 25 | 40 | 0 |
| Music | 10 | 30 | 40 | 0 |
| Sports | 3 | 37 | 40 | 0 |
| Everyday life | 4 | 36 | 40 | 0 |
| **Total** | **107** | **175** | **282** | **0** |

All seven themes have reached the inventory floor, not passed release review.
Counts are per-theme; both Food and Geography have one extra prompt. Next is independent coverage and membership review, followed by Regional/Global mode implementation. The shared
Science and Animals & nature pools require no India-only expansion. See
[independent Cinema & TV review](india-cinema-review.md) and [Music review](india-music-review.md) for the collection
and play instructions. Regional versus Global selection, daily namespacing and
Explore navigation remain implementation work after data review.

See [Sports and Everyday Life review](india-final-theme-review.md) for the last two regional candidate banks and local play commands.
