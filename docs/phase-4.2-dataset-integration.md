# Phase 4.2 — Dataset integration and regional discovery

## Catalog and rotation

131 questions (101 ordinary, 30 specialist); 8,036 canonical answers and 4,620 total aliases including generated title/year forms. Compared with Phase 4.1: +13 ordinary prompts, +457 canonical question-answer entries and +733 aliases. A single entity can occur in several question-scoped answer sets. Counts are catalog audit counts, not counts of globally unique real-world entities.

The standard seven-prompt mix is four South India, one India-wide and two general questions. Every fourth date one general question becomes international. The seven-day cooldown takes priority; a smaller/custom bank can fall back to the Phase 4.1 mix and/or relax the cooldown. The planner prefers at most one editor-designated more challenging topic (e.g., traditional crafts or film directors), with a fallback when the cooldown or smaller catalog makes this impossible. Categories are capped at two per round, and expanded topic families prevent, e.g., an IPL and another cricket question in one round. Standard play never requires a specialist filmography. Existing daily snapshots, historical scores, observations, timer rules, visual assets and the frontend are unchanged. New/changed banks have provisional recognition tiers; changed existing questions increment versions and new votes use the new fingerprint.

| New prompt (short label) | Entries |
|---|---:|
| South Indian waterfalls | 62 |
| South Indian forts | 27 |
| South Indian lakes | 39 |
| South Indian airports | 27 |
| South Indian shopping malls | 42 |
| Traditional instruments used in South India | 36 |
| South Indian pickles | 26 |
| Idli varieties | 24 |
| Traditional South Indian crafts | 41 |
| Payasam varieties | 20 |
| Men's T20 World Cup teams | 25 |
| IPL franchises past and present | 15 |
| Indian regional biryani styles | 23 |

365-day reference simulation starting 2026-12-25: 1,460 South Indian slots, 365 India-wide slots, 639 general and 91 international; all 101 ordinary prompts used, zero consecutive repeats and zero seven-day cooldown violations and no dive with more than one editor-designated challenging prompt; each dive theoretically reaches 700 estimated points. This is not a player-measured difficulty benchmark.

## Uploaded dataset review and provenance

The original ZIP archives are not included in this public repository. Dataset files without confirmed reuse permissions are used as **local candidate-discovery/checking inputs only**, not mirrored or accepted wholesale. Factual names from such candidates were independently checked with relevant directories or credits before inclusion. Source IDs in the manifest document references and limitations. Several references are category-level and some starter lists remain imperfect/incomplete; individual acceptance and cultural eligibility need further reviewer/playtester verification.

| Uploaded archive/member | Records | Use in this release |
|---|---:|---|
| archive.zip: Tamil transliterated words | 242,337 | Manually selected vocabulary/spelling candidates found in the corpus; no general dictionary or automated synonym mappings, counts never used for rarity. 161,130 occur once, so noise is substantial. |
| cricket t20.zip: players, teams | 906, 24 | Team names and selected full-player/scorecard aliases; ICC context. Afghanistan independently included despite missing from supplied table. |
| deliveries.csv.zip | 150,460 | Historical IPL team cross-check (636 matches); actual current and past franchise names independently checked. No ball-level rows or historical stats distributed. |
| indian_restaurants.csv.zip | 27,656 | Candidate chain names; added five verified brands using official/outlet directories. No ratings, prices, addresses, individual venue rows or assumed popularity. |
| cities-population.csv, cities_r2.csv | 493 each | Same 492 distinct normalized city names. Historical data includes pre-reorganization place labels; used to flag missing towns and aliases only, then checked against modern municipal directories. Added 18 place names to each broad city bank. |
| indian_food.csv | 255 | 59 rows labeled South. Checked food candidates against regional and official sources; added Bandar laddu, Obbattu/Holige and Qubani variants where relevant. No recipes or ingredient records copied. |
| Top Indian Places to Visit.csv | 325 | 80 southern rows; category ideas and candidate checks only. New tourism questions assembled using public tourism and reference sources. |
| India-Tourism-Statistics-2021-Table-5.2.3.csv | 178 | Historic monument reference for topic discovery; no visitor counts imported or used for rarity. Contains totals, not only individual monuments. |
| imdb_top_1000.csv and imdb_top_movies_1980_2026.csv | 1,000 and 16,252 | Candidate film/cast discovery only, no IMDb descriptions, ratings, posters or full tables. The large file lacks a country/language column; cannot safely classify South Indian films automatically. Independent film credits added five actors/actresses. |

### Attribution

- Younus_Mohamed. (2025). *Tamil and Tanglish Transliterated Words Dataset*. Kaggle. https://doi.org/10.34740/KAGGLE/DSV/10467951. The supplied README declares CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/). Word list used for attestation of explicitly chosen aliases; no raw comments copied.
- Contains data derived from Cricsheet (Stephen Rushe), https://cricsheet.org/, made available under the Open Data Commons Attribution License v1.0, https://opendatacommons.org/licenses/by/1-0/. The user-supplied T20 CSV derivative identifies Cricsheet JSON IDs in its data dictionary and includes ODC-By text. Its uploader identity was not included; credit is to the underlying source and the supplied derivative. Only team facts and selected player aliases included.
- Other factual name references are recorded in the catalog manifest, including TTDC, Kerala/Karnataka/Telangana Tourism, IP India, AAI, official restaurant directories, film distributors, and educational food references. Links are evidence, not a claim that all underlying publications are freely licensed for bulk copying.

## Recognition, review and future expansion

New native-script aliases (Tamil, Malayalam, Telugu and Kannada) are editorially drafted; those marked pending are allowed in the existing playtest mode but not strict review mode. They are not claimed to be native-speaker verified. Existing alias matching is scoped to each question and collisions are rejected during addition. The corpus is not installed in the runtime or treated as an answer set: e.g., unrelated occurrences such as "youtube" cannot earn a point. The ordinary answer matcher, typo confirmation, deadline and correction review process remain unchanged.

The broad film and music catalog still needs deeper source-backed expansion (especially song/artist metadata, not audio or lyrics). A future licensed MusicBrainz/Wikidata ingest with native-language reviewers should use corrected and disambiguated entities rather than automatically accepting every name. Real player data and missing-answer reports are necessary to calibrate estimated tiers and measure correctness. No raw source frequencies, restaurant ratings, film votes or visitor numbers are interpreted as player answer rates.
