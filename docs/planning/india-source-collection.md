# India source collection — first implemented checkpoint (2026-12-28)

This branch adds reproducible read-only source collectors, candidate packs, identity reconciliation, a first source-checked Food prompt preview and tests. It does **not** change the active 172-question catalog, the published daily selection, rarity calibration, historical identities, or the Culture NO_GO decision. Adiya asked to stop expanding Culture beyond 40 questions and move to Food next.

## Reproduce

Python 3.12 from the repo root. The existing catalog dependencies are unchanged. PDF extraction uses optional pdfplumber (tested 0.11.9), installed only if extracting the supplied GI PDF.

```bash
python -m unittest discover -s tests -p 'test_india_source_collect.py' -v
python -m tools.india_food_preview
# One example of fresh bounded collection (never auto-publishes):
python -m tools.india_source_collect wikidata --recipe food-origin-expanded --limit 500 --out /tmp/drifted-food-fresh
# Optional original user-supplied source files, outside Git:
python -m tools.india_source_collect gi --pdf "/path/to/State_wise_Registered_GI_of_India.pdf" --expected-count 684 --out /tmp/drifted-gi
python -m tools.india_food_candidates --input "/path/to/dishes(1).jsonl" --out /tmp/drifted-food-existing
# Reconcile the saved CC0 packs against the current catalog:
python -m tools.india_source_review docs/planning/source-packs/*/ --out /tmp/drifted-review
```

Use fresh output paths; collectors reject live data as output and do not overwrite packs. The final command verifies pack hashes and IDs, merges exact Wikidata identities across sources and calculates label collisions and overlaps; it does not automatically decide which names belong to which questions.

## Collected data

All nine Wikidata recipes executed successfully, plus the recovered user's 10,082-entity Wikidata dishes export. Exact queries, record counts, raw source hashes, candidate hashes, and language-label counts are in the individual [source packs](source-packs). These are CC0 structured facts, not audited answer banks. Capped packs are partial.

| Pool | Unique Wikidata candidate identities after exact-ID reconciliation |
| --- | ---: |
| Food | 392 |
| Culture | 204 |
| Geography | 149 |
| Cinema & TV | 150 |
| Music | 148 |
| Sports | 145 |
| Everyday life | 28 |

1,320 source candidate records across the ten CC0 packs merged into **1,216 distinct Wikidata IDs** (some entities may occur across themes). 279 have possible canonical-name overlaps with already accepted answers; 30 normalized keys point to multiple candidate identities. These are review hints, not approval decisions. Labels and aliases in up to 13 Indian/English languages were collected where present, with no generated transliteration or assumed equivalences.

The supplied GI PDF (dated 31 Dec 2025) was parsed from the original tables with all **684 expected serial rows** including multiple application IDs; none of the application numbers duplicated. 54 records are labelled Food Stuff, 225 agriculture/agricultural, 375 handicraft, 27 manufactured and 3 natural. Raw GI extraction is held outside the repository pending resource-specific reuse review; only the hash and aggregate [audit summary](source-packs/gi-audit-summary.json) are saved. A GI classification alone does not mean an ordinary dish is accepted. The ASI input was recovered and matched the existing Phase 8.5 source hash; no new raw ASI content was committed.

## Food first

The recovered full dish export matches the existing Phase 7.3 hash. Its description filter identified 255 India-associated candidates (not assumed to have Indian origin); two potentially misleading West Indies/Caribbean hints were excluded. The expanded Wikidata food-origin query provided 204 labelled candidates, and the smaller exact dish query provided 37. After exact-ID reconciliation, there are 392 candidate entities across these Food inputs. A dish's name/description may be incomplete or misleading, so additional independent cuisine/ingredient sources are needed. The code proposes 24 possible new Food scopes with per-prompt coverage counts (some counts are zero). Those are *draft question concepts*, not 24 completed playable questions.

The first real source-reconciled draft is **Name a street food commonly eaten in India.** Its [ledger](food-street-preview.csv) contains 32 selected factual dish names with item-level tourism references and candidate aliases. It spans multiple regions, with common answers like samosa, pani puri, dosa, and more specific ones like Varhadi aloo bonda and keerai vada. Regional names such as golgappa and gupchup are assigned the same preview identity. No source article prose is copied. The preview accepts 51/51 curated canonical/alias input checks and rejects 10/10 obvious negatives. Those checks are regressions, **not** independent recall or complete answer-coverage evidence. Candidate aliases, additional eligible foods, source terms, and independent playtest still need review before activation. No points or rarity are assigned by this preview.

The next Food batch should use official cuisine references to expand the high-potential prompts (street food, dishes made with lentils, traditional drinks, regional food traditions), reject duplicative and narrow concepts, and verify membership. Keep the daily pool broad and playable. Then process Geography, Cinema, Music, Sports and Everyday life. Continue source collection separately from acceptance; do not fabricate 40–50 completed questions per theme just because the extractor ran.


## Food scope and evidence follow-up

A second collector, `python -m tools.india_food_relations`, retrieved CC0 claim statements for every one of the 392 reconciled food IDs. There are **1,232 statements across 373 entities**, containing classifications, cuisines, origins, ingredient/part and material relations, with claim IDs and target labels. These are stored [separately from the entity packs](food-relations/summary.json) so they cannot be mistaken for additional unique entities. A missing claim isn't a rejection; a material or part is not necessarily a main ingredient.

```bash
python -m tools.india_food_relations docs/planning/source-packs/food-dishes docs/planning/source-packs/food-existing-export docs/planning/source-packs/food-origin-expanded --out /tmp/drifted-food-relations-fresh
python -m tools.india_food_regional_preview
```

The [four regional draft banks](food-regional-preview.csv) expand the isolated Food review to Punjabi (24), Bengali (23), Maharashtrian (21) and Odia (22) prepared dishes. Each factual dish has an item-level reference; regional association does not imply exclusive origin. Beverages, generic raw ingredients and generic meal platters are excluded. These four banks have 90 candidate question memberships and 119 known canonical/alias input regressions; all 119 matched the intended preview identity and all 40 obvious negatives were not auto-accepted. Together with Indian street food, there are now five drafted Food prompts with 122 prompt-specific candidate memberships. None is activated or independently human-validated. Don't add broad state-food questions that duplicate each other or split tiny answer pools only for the count. Source terms, fresh tests and genuine playability review remain open.

## Additional regional review banks (2026-12-28)

The regional preview ledger now also includes Gujarati (31), Goan (20), Karnataka (26), and Bihari (25) prepared-dish candidates, with references to official tourism food pages and factual brochure entries. The four banks add 102 distinct question memberships. Together with the four previous regional banks and street-food bank there are nine isolated draft Food prompts and 224 prompt-specific candidate memberships. These regional dishes are suitable for optional India Explore review, not automatically the general daily pool. The new names and candidate aliases are not active and remain subject to source-term, independent identity and game coverage review. The earlier CI run 52298379364 succeeded across Linux and Windows; CI will exercise the new preview registry and tests after this commit.

### Isolated local review catalog

The branch now contains a separate exporter for the drafted Food prompts. It creates a new copy of the current baseline data and appends the draft questions as specialist-only, then checks old fingerprints and probes ordinary selection for accidental draft activation. Do not run it into the live data or use the normal player database. Example on Linux:

```bash
python -m tools.india_food_shadow --out /tmp/drifted-food-review-data
TEAKADAI_DATA=/tmp/drifted-food-review-data/data TEAKADAI_RARITY_DB=/tmp/drifted-food-review-data/build/rarity.sqlite3 TEAKADAI_REVIEWS_DB=/tmp/drifted-food-review-data/build/reviews.sqlite3 TEAKADAI_SESSIONS_DB=/tmp/drifted-food-review-data/build/sessions.sqlite3 python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open the local UI and use Food Explore/practice. These drafts are still unranked and not complete answer banks. Old results remain isolated. No provisional rarity tiers are assigned to these new IDs; the app's existing starter reward is a placeholder, not a calibrated frequency. The exporter does not modify the existing catalog or turn independent human review into a completed validation.

## Broad drinks review

The [broad Food ledger](food-broad-preview.csv) adds 24 candidate non-alcoholic drinks, supported by TNAU, PIB, and Ministry of Tourism factual references. The scope is traditional prepared drinks enjoyed in India, not exclusive origin. Names and spelling candidates are recorded separately; aliases for regional buttermilk preparations are grouped provisionally to avoid duplicate scoring. No source prose or branded drinks are added. The isolated exporter now handles ten draft questions and 248 candidate memberships. With the 16 existing Indian Food questions this is a 26-question candidate inventory, not 26 approved questions. Run `python -m tools.india_food_broad_preview` for regression checks. Independent positive/negative inputs and source permission review are still required before activation.

## Food milestone: 41-prompt isolated review (2026-12-28)

This supersedes the earlier counts. The proposed India Food inventory is now **41 distinct question IDs: 16 unmodified existing prompts and 25 new source-checked candidate banks**. The new banks contain **592 question-specific answer memberships** (not 592 different foods regardless of question). A food may legitimately qualify for more than one prompt. Fifteen regional prompts, street food, and nine broader food/drink prompts are staged. Regional prompts are optional Explore candidates, not a forced daily rotation.

Broad prompt types include pulses, potato, dairy sweets, chicken, fish, coconut, rice flour, jaggery sweets and traditional nonalcoholic beverages. These are not the same as the existing all-India sweets, breads, snacks, breakfast, or specific South Indian dish-type banks. The broad membership ledger contains source URLs and explicit CC0 Wikidata claim identifiers where structured data was used; material or component claims were editorially screened for scope. Factual names from independent official tourism and institutional sources supplement the structured data. Raw source PDFs remain outside Git. Source permissions for eventual production use still require review.

The street prompt is now worded "Name a street food sold in India" so the evidence standard and player-facing scope align. Follow-up gap review added e.g. Dabeli, Mirchi vada, Phuchka, Bhakarwadi, Shorshe ilish and Nannari sarbath. Added 25 selected native-script label candidates linked to exact Wikidata identities in [the native alias ledger](food-native-alias-preview.csv); no inferred transliterations. Regional buttermilk names are grouped for the traditional-drinks question. Seed regression checks exercise **855/855 canonical or alias forms** and **187/187 negative controls**; these are not a measurement of independent human accuracy or comprehensive coverage. Still-open editorial issues include regional cuisine boundaries, generic-vs-specific dish families, more native spellings, missing plausible inputs, source reuse and real-player calibration. As an example, "Kozhukattai" isn't yet directly recognized in the rice-flour bank and should receive its own factual eligibility/identity review, not be auto-mapped to modak. No unreviewed answer bank is promoted to ranked games.

### Run the review

```bash
python -m tools.india_food_playtest --summary
python -m tools.india_food_playtest --list
python -m tools.india_food_playtest
python -m tools.india_food_playtest --question india-street-food
python -m unittest discover -s tests -p 'test_india*.py' -v
```

The terminal playtest samples the 41 India Food prompts, does not award or record points, and treats unmatched answers as possible coverage gaps. For the normal browser UI, build a fresh shadow directory with the earlier documented command and run the app against its separate databases. The shadow builds 197 total catalog questions, checks all 172 baseline fingerprints, and keeps all 25 new drafts out of ranked daily selection. The focused suite exercises all 25 new question IDs through the actual Food practice HTTP endpoint in an isolated database and verifies zero rarity votes and daily rounds. This is ready for **local, unranked review** only, not a complete production answer-set approval.

## Geography checkpoint: 27-prompt isolated review (2026-12-28)

Continuing after Food's 41-prompt review, the proposed India Geography pool now has **27 distinct prompts**: its 19 existing India prompts plus eight new candidate banks. No changes have been made to the live question manifest, aliases, scoring, or rarity policy.

| Candidate prompt | Source-checked entries | Inherited regional entries | Total |
| --- | ---: | ---: | ---: |
| Indian seaports | 54 | 0 | 54 |
| Indian dams | 50 | 0 | 50 |
| Indian islands | 30 | 0 | 30 |
| Indian mountain or hill ranges | 23 | 0 | 23 |
| Indian lakes and reservoirs | 20 | 39 | 59 |
| Indian waterfalls | 7 | 63 | 70 |
| Indian beaches | 26 | 28 | 54 |
| Indian airports | 65 | 27 | 92 |
| Total | 275 | 157 | 432 |

The [Geography candidate ledger](geography-preview.csv) records factual names, evidence URLs and locators, provisional aliases and review status. The main source families are the PIB port and airport lists, CWC's National Register of Specified Dams, government island administrations and tourism authorities, school geography textbooks, and MoEF wetland documentation. Airport lists are dated reference lists, not a claim of current commercial flight service. No raw source documents or article prose are imported. Source reuse permissions still require review. The inherited entries explicitly retain their legacy answer IDs and grouped reference URLs in the preview; they have not been freshly verified individually. The city candidate pack is not accepted wholesale because its collected entities include villages and administrative units. The new lakes, waterfalls, beaches and airports prompts are nationwide expansions of narrower regional scopes, not additional copies of the same scope; keep these overlapping scopes apart in any future ranked schedule.

The builder rejects normalized label collisions inside each question. For example, Havelock and Swaraj Dweep resolve to the same preview identity, and Sitra airport resolves to the inherited Coimbatore airport entry. A misspelling like Havlok only offers a correction. The native-script alias for Mettur Dam is included as a review candidate; this is not comprehensive multilingual support. Bare river/reservoir names used as ambiguous dam aliases were excluded. The inherited beach/town bank is filtered to explicitly named beaches so that towns are not silently accepted as beaches. Individual geographic entities, aliases (including airport codes), umbrella/subfeature relationships and source terms need further review. Coverage is not comprehensive, particularly for northern and northeastern waterfalls, inland islands, smaller airports, and lakes not represented in the current list.

The fixed checks exercise 981/981 known canonical or alias inputs and 64/64 negative controls without automatic false acceptance. These are seeded regression checks, not unseen-input recall, independent human validation or real-player rarity. The combined Food + Geography shadow adds 33 new draft prompts and 1,024 candidate memberships to the 172-question baseline. Every baseline fingerprint is preserved, drafts are excluded from daily selection, and the actual practice API is tested for the eight new Geography IDs using isolated SQLite databases. No real player data is involved.

### Play locally without activating candidates

```bash
python -m tools.india_geography_preview --summary
python -m tools.india_geography_preview --list
python -m tools.india_geography_preview --question india-airports
python -m tools.india_geography_preview
python -m tools.india_geography_shadow --include-food --out /tmp/drifted-india-review
TEAKADAI_DATA=/tmp/drifted-india-review/data TEAKADAI_RARITY_DB=/tmp/drifted-india-review/build/rarity.sqlite3 TEAKADAI_REVIEWS_DB=/tmp/drifted-india-review/build/reviews.sqlite3 TEAKADAI_SESSIONS_DB=/tmp/drifted-india-review/build/sessions.sqlite3 python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Choose Geography or Food in Explore. Use a new output directory for every rebuild and a separate browser profile/private window if you want to avoid mixing local UI history. These are unranked review banks; the existing application may show placeholder starter rewards. The terminal preview is a pure recognition check and stores no scores. Geography still needs at least 13 genuinely distinct, well-supported prompts to reach the 40-prompt target, followed by unseen-answer and human review. Do not claim that the target has been met or switch to a new pack simply to inflate question counts.
