# Drifted

Drifted is a rarity trivia game with a shared Daily Dive and regional or global themed Explore dives.

## Explore beta

Run `python -m tools.explore_beta` for the [combined local playtest](docs/explore-beta.md) with two-player pass-and-play. Daily Dive and Archive use the base catalog.

Phase 10 adds [provisional Explore rarity and optional private calibration](docs/explore-beta.md#phase-10-rarity). The expanded answers score immediately without a network request or playtest data.

Phase 11 adds 19 constrained challenges, 60 optional scenario-style prompt presentations, regional spelling variants and faster advisory spelling lookup. See [the beta testing guide](docs/explore-beta.md#phase-11-explore-quality).

Phase 13 adds [Global answer reliability, template-aware rotation, structural audits and private playtesting](docs/phase-13-answer-reliability.md). The larger review catalog includes questions outside the player menu.

The [casual Explore menu](docs/global-casual.md) offers 243 Global and 377 Regional prompts, with 592 distinct prompts before Daily reservations. Phase 15 pauses 18 prompts for reliability review. Run `python -m tools.answer_reliability --diagnostic` after building the expanded beta. Recognition still needs blind human validation.

## Base game

The catalog contains 172 date-versioned questions, 12,014 canonical answers and 7,998 alias entries (including generated title-plus-year forms). Provisional alternate spellings are enabled in playtest mode. The rarity engine, timed daily rounds and local web API are implemented; the public online game is still in development.

| Geography | Answers | Cinema | Answers |
| --- | ---: | --- | ---: |
| Tamil Nadu districts | 38 | Rajinikanth, 1990–2025, any language | 47 |
| Kerala districts | 14 | Dulquer Salmaan, Malayalam, 2012–2025 | 28 |
| Karnataka districts | 31 | Puneeth Rajkumar, Kannada, 2002–2022 | 34 |
| Andhra Pradesh districts | 28 | Allu Arjun, Telugu, 2001–2024 | 24 |
| Telangana districts | 33 | | |
| Total | 144 | Total | 133 |

| Director | Answers | Composer | Answers |
| --- | ---: | --- | ---: |
| Mani Ratnam, 1983–2025, any language | 29 | Anirudh Ravichander, Tamil, 2012–2025 | 39 |
| S. S. Rajamouli, 2001–2022, any language | 12 | Sushin Shyam, Malayalam, 2014–2024 | 27 |
| Jeethu Joseph, 2007–2025, any language | 19 | Ravi Basrur, Kannada, 2014–2022 | 27 |
| Upendra, 1992–2024, any language | 11 | Devi Sri Prasad, Telugu, 2018–2025 | 24 |
| Total | 71 | Total | 117 |

These new questions use the lead feature director credit, or original music composition (including guest song and background score credits). Producer/writer-only roles, singing-only credits and recycled tracks alone are not eligible. The date and original language filters are explicit. For example, Eega and Naan Ee share one film ID, while Yuva and Aayutha Ezhuthu are separately filmed productions. Kundapura Kannada is included for Ravi Basrur, and feature-length anthology segments are included for Anirudh.

The film answer sets are bounded filmography snapshots, not claims that all real-world film credits have been exhaustively identified. Lead roles, supporting roles, cameos, motion capture and song appearances in features count. Narration-only roles, shorts, documentaries, series, producer-only credits and titles outside the prompt's date/language limits are excluded. Separately filmed language productions with distinct titles are separate entries; approved dub names are aliases.

## Phase 7.8 — Indian culture 40-prompt beta

The culture theme reaches its 40-question inventory target with 2,045
prompt-specific canonical entries. Eighteen new Explore-only prompts cover
heritage, performing arts, crafts, history and writing systems. Regional
aliases and missing entities are expanded without changing frozen snapshots.
The held-out quality and real-player rarity gates remain open. See
[coverage report and local voluntary playtest instructions](docs/phase-7.8-culture-coverage.md).

## Phase 7.7 — Official Indian culture source review

Indian culture now has 22 of the 40 targeted prompts, 1,402 prompt-specific
canonical entries and 1,143 aliases. Seven existing questions are expanded,
and six source-backed Explore-only prompts cover painting, embroidery,
pottery, palaces, Buddhist heritage and rock-cut caves. The three uploaded
official documents are not redistributed. The selected factual additions have
record-level provenance; provisional tiers are not measured popularity.
This is an intermediate data batch, not completion of the held-out quality
gate. See [Phase 7.7 source review](docs/phase-7.7-official-culture.md).

## Phase 7.1 — Player-reported regional answer fixes

"Kollu parupu" now resolves to Horse gram; "paasi parupu" resolves to
Parippu payasam in the payasam question and to Moong dal in the pulse question.
146 selected aliases and one distinct chana dal payasam answer are added,
with explicit question-scoped short forms and source references.
Previously frozen challenges are unchanged. See
[Phase 7.1 playtest review](docs/phase-7.1-playtest-aliases.md).

## Phase 7 — Regional vocabulary and everyday prompts

Five new ordinary prompts, 974 more canonical question-answer entries and
241 aliases, with selective GeoNames and TNAU source review. South Indian
city/town coverage increases to 500 entries and India-wide coverage to 928.
The 118 ordinary prompts retain a seven-day cooldown and five provisional
rarity tiers; none of these estimates are player-measured probabilities.
See [Phase 7 review and attribution](docs/phase-7-regional-datasets.md).

## Phase 6 — Public dataset expansion

Eight new broad question types (pasta, cheese, human bones, professions, household
appliances, toys, sports equipment and storage containers), 958 new canonical
entries, and 482 aliases, including 226 selective Tamil, Malayalam, Telugu and
Kannada romanizations. Existing answers keep their stable identity; alternative
spellings earn the same rarity as the canonical answer. Only approved entries
from the candidate pack are active. Estimated rarity is editorial and remains
separate from measured player statistics. See [Phase 6 review and attribution](docs/phase-6-public-datasets.md).

## Phase 4.5 — Beta corrections and answer exploration

Five reported answer gaps are now covered, alongside further regional spellings.
The Dive log offers examples from a guest's own expired daily dives, grouped by
the original frozen rarity tier and marked estimated, calibrating or measured.
The server rejects exploration of active or future dailies. The game now has optional original event-driven sound effects and brighter tier-specific reveal lighting; there is no background audio. Use Sound on/off to change the locally saved preference.
The existing discovery journal remains unchanged.
See [Phase 4.5 notes](docs/phase-4.5-beta-exploration.md) for the pilot checklist.

## Personal dive log

Open **Dive log** from the surface or a completed result. Lifetime daily
statistics and paginated history derive from the current guest's existing
server-side frozen scorecards. See [Phase 4.4 notes](docs/phase-4.4-dive-log.md).
The log excludes practice, does not reveal answer banks, and distinguishes
estimated/calibrating Trench rewards from measured ones. It does not require
a new account or a second score database. Losing the anonymous guest token
loses access to the associated history.

## Private beta diagnostics

Phase 4.3 adds an operator-only, read-only audit of exact-snapshot rarity
observations, opened daily-v4 question outcomes, correction queue pressure
and strict native-script answer coverage. No real player data is seeded,
no answers or player identifiers are printed, and missing databases are not
created. Use separate pilot databases and follow the
[private beta protocol](docs/phase-4.3-private-beta.md).

```sh
python -m engine playtest-audit --summary-only
```

For a dedicated pilot, provide the same database paths the server uses with
`--rarity-db` and `--reviews-db` before the command. Omit `--summary-only`
to inspect question-level statistics. Keep this report private; it is not
an API endpoint or a measure of all rejected answers. Prompt selection, scoring
and the visual interface are unchanged.

## Everyday question bank

Phase 4.2 expands the standard casual pool from 88 to 101 prompts (131 total), adding ten South India-focused questions and three India-wide questions. Four South India questions, one India-wide question and two broad prompts form a typical seven-prompt dive; every fourth day one broad slot becomes international. The new answer banks cover regional waterfalls, forts, lakes, airports, malls, instruments, pickles, idli, crafts, payasam, IPL and T20 teams, and biryani styles. The supplied Kaggle archives were audited; eligible factual names and spelling candidates were filtered and independently checked where necessary. Existing cinema, restaurant, food and city questions have additional entries. The reference simulation retains the seven-day cooldown. The source-backed starter banks are not exhaustive; native-script variants and estimated rarity require regional player review. See [Phase 4.2 dataset notes](docs/phase-4.2-dataset-integration.md), [Phase 4.1 notes](docs/phase-4.1-regional-calibration.md) and [Phase 4.0 report](docs/phase-4.0-content-rotation.md).

Twenty accessible prompts added in Phase 3.6 cover familiar topics such as fruit, vegetables, clothing, vehicles, drinks, sports, snacks, festivals, countries and movie genres. They add 1,264 canonical answers and 548 aliases. These are curated starter lists with provisional rarity estimates, not exhaustive inventories. Previously published questions and specialist prompts remain available for historical rounds and curated schedules. Phase 3.7 originally kept hill stations and traditional South Indian breakfast out of ordinary rotation; Phase 4.1 re-enables them in moderation alongside broader regional prompts.

The new snapshots cover 908 films released in 2024 across Tamil, Telugu, Malayalam and Kannada, Indian states, major peninsular rivers, South Indian hill stations, National Film Award playback singers, Carnatic instruments, breakfast dishes, Kerala sadya, classical dance, harvest festivals, Dashavatara traditions, Tamil Nadu temples, Chennai malls and South Indian restaurant chains. Original language and year boundaries are explicit. Open-ended categories are **initial, source-backed snapshots**, not exhaustive inventories: valid missing names and aliases can be submitted to the review queue. The year-based movie lists are not a claim of complete film-release coverage. All new titles start with provisional editorial recognition tiers; no observed popularity is fabricated. Generic franchise abbreviations and known alternate names are curated separately. New content does not change previously published daily snapshots.

## Play the local build

```sh
python -m pip install -r requirements.txt
python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open **http://127.0.0.1:8000/**. Drifted uses the uploaded ocean-column design:
the animated depth ruler, drifting marine snow, progressive darkness, "Cast off",
"Drop it", and the original tier vocabulary: Obvious, Familiar, Uncommon, Rare,
Trench (10, 25, 50, 75, 100 points). The API still uses the stable tier IDs and
verified frequency-derived scoring. No account is required; the guest token
persists on this device.

Seven prompts are standard for new daily challenges. Each has a server-enforced
25-second answer window. Submit an answer or skip; the prompt and input disappear,
the original amber ray descends through the ocean, then the reward appears.
**Next prompt** opens the next 25-second window. A refresh cannot reset an open
window or skip the reveal. Depth is always **10 metres per displayed game point**,
so 75 points means 750 m and a perfect seven-prompt round is 7,000 m.

Measured tiers use real frozen answer-frequency data. Before 100 accepted
observations, the game uses explicitly labelled recognition estimates from
`engine/rarity_estimates.json` (editorial game balancing, not surveyed popularity).
All 8,040 current canonical answers have provisional estimates; all 101 ordinary
prompts support all five reward tiers. From 100 through 699 observations new
daily challenges and practice blend editorial and measured **game scores** using
`game-calibration-v1`, moving linearly toward the measured value and rounding
to the nearest of the five reward tiers (ties favor the higher tier). At 700
observations, only the measured reward is used. Actual Wilson statistics remain
unchanged and separately accessible in the resolved receipt; no counts are synthesized.
Uncovered/new-version answers without an estimate earn 10 starter points when
unmeasured. Daily slots freeze the policy and estimate alongside counts; older
published challenges keep their original rewards. `total_points` remains the
frequency-only score, `game_score` and `game_points` are gameplay rewards, and
`points_basis` distinguishes measured, blended, estimated and starter rewards.
Practice checks do not affect daily scores, observations or streaks. The submitted
answer visibly sways and sinks in its tier color before the reward appears.

To try the new daily format today if your existing daily was already published,
use a separate local database without touching the live data (PowerShell):

```powershell
$env:TEAKADAI_RARITY_DB = "build/dev-reveal.sqlite3"
python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Use a fresh filename if that demo store already contains today's challenge.
Unset the variable with `Remove-Item Env:TEAKADAI_RARITY_DB` after testing.
Practice works immediately with your normal database. The midnight boundary is IST.

The root `index.html` is the canonical interface. Run the Python API rather than
opening the root HTML directly: a static-only host cannot validate or score the
daily game. The previous illustrative chart and retired tea artwork are
available in Git history, not used by the live game.

### Mariana-inspired trench

The upper kilometre keeps the shallow fish schools and occasional distant
ray; geometric plant, jelly, vent and deep-animal scenery is no longer
generated. As earned depth increases, world-anchored cliff walls narrow
into a dark canyon. Layered rock profiles, mineral seams, sparse marine
snow and the original amber player ray replace dense creature renderings.
The ray stays within the visible water channel. Zone boundaries and the
five-tier rarity celebrations remain intact. The geometry is a fictional,
Mariana-inspired game environment, not a scientific bathymetric map.
Reduced motion depicts the same depth without the animated descent.

### Free archive

Choose **Archive** from the surface or a result screen. A date picker
and a paginated list offer unlimited replays of closed dates, with
25 seconds per prompt, the same answer matching, and the normal descent.
Actual published dates use their immutable original questions, matching
rules and rarity snapshots. Missing dates since 1 December 2026 (the
existing dive-number origin) are marked as reconstructions and separately
frozen when first opened using the then-current catalog and recognition
estimates. They are not backdated daily publications.

Archive replays are free and separate from daily scores, player votes,
streaks and competitive history. They use the practice-style local
prompt countdown; validation and rarity scoring remain server-side,
but no authoritative replay scorecard is stored. They can unlock local
cosmetic journal discoveries, labelled as archive. Today's and future
dates are rejected by the server using the IST boundary. See
[archive and trench notes](docs/phase-4.6-archive-trench.md).

### Discovery Journal (Phase 3.8)

The surface and results screens open a personal field journal of 12 original
illustrated marine-life discoveries. Reaching depth milestones, finding
Uncommon/Rare/Trench answers, and completing mastery challenges unlock specimens
automatically when the answer reveal settles; no additional waiting or action
is needed. Locked entries give the objective without naming the creature.
New discoveries also appear in the results screen. Milestones are gameplay
objectives, not claims about the organisms' actual habitat depths.

Both practice and daily dives contribute to the same collection. Unlocks are
cosmetic and use the displayed reward receipts (including labelled estimates);
no score, timer, rarity count, streak or answer-bank changes are made. Each
creature can be discovered once. The journal is saved locally in browser
storage, not in a server account; clearing site data or changing browsers
does not carry the collection over. It can also be used with old scorecards
when they are opened. There is no new network or external asset dependency.

Browser-controller and presentation tests:
`node --test tests/test_frontend.mjs tests/test_browser_flow.mjs tests/test_ocean.mjs tests/test_journal.mjs tests/test_world.mjs tests/test_sound.mjs`.

## Quick start

Python 3.10 or newer is sufficient. Install the API and Python test dependencies with `python -m pip install -r requirements.txt`. The core catalog itself needs no external data downloads.

```sh
python -m engine build
python -m engine audit
python -m engine questions
python -m unittest discover -s tests -v
python -m engine check district-tn Kovai --playtest
python -m engine check cinema-rajinikanth "Ra.One"
python -m engine check cinema-rajinikanth "Yejaman"
python -m engine check cinema-allu-arjun "DJ" --playtest
python -m engine check cinema-dulquer-salmaan "Kalki 2898 AD"
```

Use python3 if that is the installed command on your machine. The CLI emits UTF-8 on both direct terminals and redirected pipes, including on Windows. If your terminal font does not display regional scripts, use a font with the relevant script support. The optional `$env:PYTHONUTF8 = "1"` PowerShell setting also enables UTF-8 for other Python processes.

The matcher recognizes canonical titles and reviewed aliases by default. Add `--playtest` for provisional spelling, transliteration and native-language aliases. Possible typos are suggestions requiring confirmation. Ambiguous titles return candidates including the release year and languages.

## Source discovery and review

Phase 1.2 added a reusable film/credit model and live Wikidata cast discovery. Phase 1.3 extends discovery to principal film directors and composers (Wikidata P57 and P86), with the same review-only workflow. The P86 query is broader than score/song subtypes, so external credits still need independent verification.

```sh
python -m engine discover-films cinema-rajinikanth --output build/rajinikanth-candidates.json
python -m engine discover-films cinema-allu-arjun --output build/allu-arjun-candidates.json
python -m engine discover-films cinema-mani-ratnam --output build/mani-ratnam-candidates.json
python -m engine discover-films cinema-anirudh-ravichander --output build/anirudh-candidates.json
```

The optional discovery command queries the public Wikidata Query Service. No API key is needed. You can supply previously downloaded SPARQL JSON using `--from-json path/to/results.json` rather than accessing the network. Discovery groups records by Wikidata entity identifier, retains missing dates and languages for investigation, flags possible scope mismatches, and suggests existing catalog matches by normalized title. It never changes approved data or publishes new answers.

The four queries were run successfully during Phase 1.2 on 19 December 2026 and returned 260 candidate entities (160 Rajinikanth, 40 Dulquer Salmaan, 36 Puneeth Rajkumar, 24 Allu Arjun). The snapshots in `data/candidates/` are retained as captured before the follow-up reviews. They include films outside the question windows, incomplete records and potential incorrect credits. Title matches are only hints. For example, Wikidata returned the Japanese release year for Muthu; the question uses the original film's release year. Some actor credits were not corroborated.

`data/candidate_reviews.csv` records follow-up decisions for the 20 initially unmatched candidates requiring review, including alias additions, confirmed exclusions and unverified credits requiring further investigation. Approved and provisional aliases are stored separately by status. Other title-matched candidate rows have not all been independently researched. The seed datasets use credited filmography reference lists as documented in the manifest; Wikidata supplements those sources and is not assumed complete.

Phase 1.3 captured eight more queries (255 candidate entities) on 19 December 2026. The new reports retain the requested credit kinds. The candidate counts vary substantially: for example, Ravi Basrur has only 10 Wikidata candidates across all dates and languages, fewer than the 27 in the scoped seed. This is why discovery supplements, rather than replaces, the source filmographies. The 19 initially unmatched candidates needing review are documented in `data/creator_candidate_reviews.csv`. Eight verified alternate titles/spellings were added; other records include original-language exclusions, unverified credits, future films, duplicate entities and partial directing credits. These decisions do not imply that every title-matched candidate or seed credit was independently verified against primary credits.

Wikidata structured data is released under CC0. See [Wikidata licensing](https://www.wikidata.org/wiki/Wikidata:Licensing) and [data access](https://www.wikidata.org/wiki/Wikidata:Data_access). Filmographic records contain factual titles, dates, language and credit classifications. Source URLs identify the directories, actor sites, filmographies and cross-checks consulted. Site text, movie artwork and other copyrighted media are not redistributed.

## Player correction and moderator review (Phase 1.4)

Strict matching never treats an unknown answer, spelling suggestion or ambiguous match as correct automatically. A player can file a report against the exact question snapshot. Normalized repeats are grouped by question fingerprint, with the submitted variants, optional HTTPS references, notes, timestamps and occurrence count stored locally in SQLite. The count is **not** unique players, a popularity measurement, or a vote for acceptance.

### Example: an alternate spelling

Run these from the project root. Replace REPORT_ID with the returned ID and provide a real, independently checked source URL instead of the illustrative example.test address.

```sh
python -m engine check district-tn Kovai
python -m engine report district-tn Kovai --note "Alternate spelling of Coimbatore"
python -m engine reports
python -m engine review-show REPORT_ID
python -m engine review-decide REPORT_ID alias --target tn-coimbatore --source https://example.test/verified-reference --reason "Explain the evidence after reviewing it"
python -m engine review-stage REPORT_ID --output build/staged-data
python -m engine --data build/staged-data check district-tn Kovai
python -m engine --data build/staged-data audit
```

The example link is a placeholder, not evidence; the command validates only HTTPS URL syntax. A local moderator must verify factual eligibility against the exact question scope and its date. Approval is a decision, not publication. An approved report must be staged into a new directory; staging checks provenance, collisions, version freshness, unchanged unrelated questions and existing accepted answers. It increments only the affected question's version and never edits the original data directory. The correction ledger and source reference are included in the staged source data; the private database, notes, duplicates and unapproved submissions are not.

Review a rejected report with `python -m engine review-decide REPORT_ID reject --reason "Why the answer is outside scope"`. Evidence is required for approvals; a reason is always required. Repeated reports do not reopen a rejected decision. Ambiguous labels cannot be forced to one entity via an alias. Correcting an already published ambiguity or an overlapping shared-credit scope requires manual source review.

### Genuine missing answers

A moderator can verify and add a new canonical answer rather than forcing it to be an alias. Supply a JSON proposal and the verified reference:

```sh
python -m engine review-decide REPORT_ID missing --proposal build/proposal.json --source https://example.test/verified-reference --reason "Explain verified eligibility"
python -m engine review-stage REPORT_ID --output build/staged-missing
```

Proposal shapes (fictional examples, not dataset entries):

- Geography: `{"answer_id":"tn-example","canonical_name":"Example district"}`. Eligibility for the dated district list must be checked by the moderator.
- Existing film: `{"film_id":"film-tamil-2019-petta","credit_kind":"composer"}`. Reuse the stable film ID without changing its metadata. The proposed credit is illustrative only; verify the actual person and credit.
- New film: `{"film_id":"film-tamil-2020-example","title":"Example film","release_year":2020,"languages":["Tamil"],"format":"feature","credit_kind":"composer"}`. Year, original language, format and role are validated against the question; possible duplicate identities are refused for manual reconciliation.

Missing-answer staging increments expected count by exactly one; alias staging does not. New cinema answers are generated from the film-credit model. A previously accepted label must keep its identity in both strict and playtest modes. An already stale report must be resubmitted against the current snapshot; if multiple approvals target one question version, publishing one requires the remaining reports to be re-reviewed against the new version.

### Publishing and privacy

The default private queue is `build/reviews.sqlite3`; set `--reviews-db PATH` before the command to choose another database. Keep it outside source control, never put passwords or personal data in reports, and keep backups as appropriate. Only the accepted label/answer ID, evidence source, correction ID and version belong in the public correction ledger. No evidence link is opened by this tool. Use a trusted source without private query tokens. No live authentication, moderation permissions, HTTP API, anti-spam quotas or player-facing UI are implemented yet; the CLI assumes a trusted local operator.

To publish, review the staged diff and copy only the intended source changes into a feature branch, update the expected-count tests when applicable, run the full test suite, and merge after review. Do not overwrite a released snapshot or historical scores. The report shows `catalog_status: applied` only if the supplied catalog contains the approved correction and resolves it to the expected answer in a newer question version. This does not prove a server deployment; `current` means the submitted snapshot is unchanged, and `stale` means the snapshot no longer matches.

## Phase 2.1: frequency-based rarity

The scoring engine uses actual **accepted answer observations**, not guessed popularity, Wikipedia visits or answer-correction report counts. An observation is the first strict canonical match by an opaque participant ID for an exact question fingerprint. Spelling variants and confirmed canonical answers share the same answer ID. Unconfirmed typos, ambiguous answers, invalid answers and provisional aliases do not count. A participant ID is not proof of a unique person; trusted local operators must supply stable IDs.

The default mixed-language reactions are deliberately playful:

| Stable tier ID | Reaction | Language | Points | Conservative frequency bound |
| --- | --- | --- | ---: | --- |
| common | Meh, da! | Tamil colloquial | 100 | 20% or higher |
| familiar | Parledu! | Telugu colloquial | 250 | 8% to below 20% |
| rare | Adipoli, chetta! | Malayalam colloquial | 500 | 3% to below 8% |
| deep_cut | Sakkath, guru! | Kannada colloquial | 750 | 1% to below 3% |
| kodi | Oru kodi! | Tamil colloquial | 1,000 | Below 1% |

These reactions are draft product copy, pending native-speaker feedback. Select `--locale mixed/ta/ml/te/kn/en` (one value) for mixed romanized slang, Tamil, Malayalam, Telugu, Kannada or English. Changing the language never changes the numeric score. "Oru kodi" is a playful reaction, not a cash prize.

The policy `frequency-wilson-v1` requires at least **100 accepted observations for that exact question snapshot**. Before that, correct answers are accepted but unranked with no numeric score; they can still contribute data. After that, observed share is the answer's count divided by total observations. A tier uses the upper bound of the 95% Wilson binomial interval (z = 1.96) to avoid treating a small sample as overwhelming evidence of rarity. Zero observations of a specific answer are not certainty of zero popularity. For example, after 100 observations, an unseen answer's upper bound is about 3.7%, so it receives rare rather than the jackpot. After 1,000 observations, an unseen answer's upper bound is about 0.38%. These are illustrative mathematical examples, not collected player statistics. Sampling uncertainty is not the same as population representativeness; a self-selected playtest cohort can be biased. The threshold and points are initial balancing choices.

### Local calibration and play

```sh
python -m engine rarity-tiers
python -m engine rarity-tiers --locale ml
python -m engine rarity-record district-tn player001 Coimbatore
python -m engine rarity-record district-tn player002 Ariyalur
python -m engine rarity-stats district-tn
python -m engine rarity-freeze district-tn
python -m engine rarity-play SNAPSHOT_ID player003 Tiruppur --locale kn
```

The commands demonstrate a small local exercise; the example participant IDs are not real player statistics. Use a separate database for demos and synthetic fixtures. Supply a stable random opaque identifier (8–128 allowed ASCII characters) per real participant and substitute the returned snapshot ID. Do not use personal names, phone numbers, emails or account secrets. The local store hashes identifiers, but hashing is pseudonymization, not guaranteed anonymity.

Freezing creates a content-addressed snapshot containing the exact question, eligible answer forms, source metadata and canonical answer counts. Future observations cannot change the snapshot's reference frequencies. Playing accepts only one canonical pick per participant per frozen snapshot, stores the scoring receipt, and records a calibration vote if that participant has not already contributed one to the exact question fingerprint. Identical accepted retries return the same score with the selected language; a different accepted pick cannot replace the previous one. Unresolved inputs do not consume the accepted pick. Correction releases with a changed version or fingerprint start a fresh reference population; old snapshots retain their matching rules and scores. Future scoring revisions must preserve the semantics of policy v1 and introduce new policy IDs rather than changing historical rules.

The private store is `build/rarity.sqlite3` (override via global `--rarity-db PATH`). The `rarity-stats` and `rarity-snapshot` commands reveal counts for operator auditing, not for players before choosing. Keep the database outside source control. No synthetic counts are seeded, no report counts are used, and no live player database has been collected. Public authentication, anti-Sybil controls, submission limits, server-enforced daily rounds, aggregation privacy, calibration recruitment and deployment are future work. The local CLI assumes a trusted operator.

## Phase 2.2 — Daily rounds

From 30 December 2026 (IST), new automatic daily challenges use seven distinct broad general or international questions; India-specific prompts are reserved for Explore. Earlier automatic dates retain their historical rotation (four South India-focused, one India-wide and two broad topics). At most two prompts share a category, and overlapping question families cannot appear together. The planner prefers at most one more challenging editor-designated prompt per dive (not a measured difficulty claim). Specialist filmographies are kept out of the standard casual rotation. Phase 4.1 prioritizes questions not seen in the preceding seven days; the planner falls back to least-recently-used options if a category is too small. A deterministic reference calendar supports clean installs and simulations, while real published history overrides planned history whenever present. Publication and practice exclusions use the same read-only preview, and frozen challenges are never rewritten. Practice uses the same category planner with a random seed, excluding today's daily prompts. The daily resets at midnight India Standard Time (UTC+05:30). A small custom catalog may produce a shorter round. The first start publishes today's challenge atomically unless an operator has pre-published it. All players use the same immutable question and rarity snapshots. Operators can curate one to ten distinct questions for today or a future date; the counts are frozen **at publication**, not at midnight. A published challenge cannot be replaced or backdated. Older published `daily-v1` challenges keep their original untimed rules. Previously frozen `daily-v2` challenges retain their 300-second round timer. Frozen `daily-v3` challenges retain automatic consecutive 25-second windows. New challenges use `daily-v4`: each question opens on explicit continuation after the prior reward reveal.

Try a curated local round using an isolated demo database (do this before starting that day's demo challenge):

```sh
python -m engine --rarity-db build/demo.sqlite3 daily-publish --questions district-tn cinema-mani-ratnam cinema-ss-rajamouli
python -m engine --rarity-db build/demo.sqlite3 daily-start player001
python -m engine --rarity-db build/demo.sqlite3 daily-answer CHALLENGE_ID player001 1 Coimbatore
python -m engine --rarity-db build/demo.sqlite3 daily-next CHALLENGE_ID player001 2
python -m engine --rarity-db build/demo.sqlite3 daily-answer CHALLENGE_ID player001 2 Thalapathi
python -m engine --rarity-db build/demo.sqlite3 daily-next CHALLENGE_ID player001 3
python -m engine --rarity-db build/demo.sqlite3 daily-pass CHALLENGE_ID player001 3
python -m engine --rarity-db build/demo.sqlite3 daily-scorecard player001
python -m engine --rarity-db build/demo.sqlite3 daily-streak player001
```

Replace `CHALLENGE_ID` with the returned ID, and use an opaque stable participant identifier rather than personal info. For a normal automatic challenge, omit the publish command and read the current prompt from `daily-start`. Use `daily-today` to inspect publication status, `daily-scorecard PLAYER --date YYYY-MM-DD` to view a historical round, and `--locale ml` (or any supported locale) to change reaction labels.

Only the current prompt and the player's own resolved results are returned. A wrong, ambiguous or typo-confirmation response does not consume a question: the player can enter an answer again or explicitly pass. When a submitted typo has exactly one suggested canonical answer, the input is filled with that answer and Enter confirms it; the player can still edit it. Multiple candidates remain explicit choices. No points are awarded before confirmation, and the original countdown continues. A valid accepted or passed pick is final. Identical retries are idempotent; a challenge ID prevents a stale submission crossing into a new day. Each new v4 question gets **25 seconds**, starting at round start or a server-persisted `daily-next` / `POST /api/v1/daily/next` request for that position. A resolved prompt enters `phase: reveal` without exposing the next question or starting its clock. Opening a window is idempotent, the API refuses answers and reports before opening it, and unresolved attempts never extend its deadline. A timed-out prompt also enters reveal; it cannot create a calibration vote. Midnight IST caps all windows and resolves any unreached questions, even when waiting at a reveal. Historical v3 rounds continue to open successive windows at resolution or timeout. A completed v4 scorecard contains `game_score`, `starter_answers`, `estimated_answers`, and each receipt's `game_points` and `points_basis`. Frequency-only `total_points` remains null for a wholly unranked round, while estimated and starter rewards count toward the visible game score. No synthetic player observations are created. A streak requires a completed daily round (including timeout completion) with at least one accepted answer; a player who has not finished today retains yesterday's streak until the day ends. A cold-start correct answer still qualifies.

Use `daily-report CHALLENGE_ID PLAYER POSITION ANSWER --source URL --note NOTE` to submit an unresolved answer against the exact frozen question to the private review queue. In question-timed rounds, reports must target the currently unresolved question before its deadline. Historical round-timed challenges retain their previous report behavior. Reports never alter the active challenge or grant points automatically. Approved corrections affect future releases, subject to review and a new question fingerprint.

The shared rarity SQLite store also holds daily challenge, round and pick records. The CLI is for local trusted playtesting; it is not yet a secure public service, nor does it render a live ticking timer. The web API enforces the engine deadline using server time; the frontend displays the countdown. A public API needs server-managed identities, rate limiting, moderation access control and deployment. Do not expose operator commands or private databases to players.

## Phase 2.3 — Web API (local playtest)

Install the API/test dependencies once, then run the development server:

```sh
python -m pip install -r requirements.txt
python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open [interactive API docs](http://127.0.0.1:8000/docs). The CLI still works without HTTP dependencies; the complete unit suite now requires the listed packages. APIs use JSON, UTF-8 and the `/api/v1` prefix.

### Play flow

1. `POST /api/v1/session` creates an anonymous guest and returns a random bearer token once. In the docs use **Authorize** with that token. Store it privately for later requests; no real name, email, or password is needed.
2. `POST /api/v1/daily/start` with `{"locale":"mixed"}` starts/resumes today's timer and returns the current prompt, challenge ID, position and server-issued deadline. The same token resumes the same round across app restarts.
3. `POST /api/v1/daily/answer` with the returned `challenge_id`, integer `position`, answer text, and optional `locale`. Check `submission_status`: accepted, unresolved, duplicate, already_resolved or time_expired. The nested `scorecard` has the authoritative game state; unresolved answers include a `match` result with a suggestion only when appropriate.
4. `POST /api/v1/daily/pass` uses the same challenge ID and position, without answer text.
5. `GET /api/v1/daily/scorecard` reads the current or historical result, finalizing a timeout if needed. Resolved results include their frozen prompt and category.
6. `GET /api/v1/practice/prompts` returns non-daily practice prompts without answer lists; `POST /api/v1/practice/check` with `question_id` and `answer` validates an answer and returns a read-only gameplay reward without writing data. Both require a guest session.
7. `POST /api/v1/practice/report` accepts an unresolved non-daily practice answer (`question_id`, `answer`, optional `source` and `note`) and sends it to the same private moderation queue as daily reports. It requires a guest session, shares the report rate limit, and never grants points or records a vote.

The client should render remaining time from `deadline_at` and `server_time` (UTC ISO timestamps), and refresh state when the current countdown reaches zero to advance to the next question. It must never send a player ID, clock, answer ID, score, snapshot ID or rarity count. A client changing its own clock cannot extend the server deadline.

| Method | Path (after /api/v1) | Guest token | Purpose |
| --- | --- | --- | --- |
| POST | /session | No | Create guest session |
| DELETE | /session | Yes | Permanently revoke that token; old guest progress is not recoverable with a new token |
| GET | /daily | No | Current challenge publication status or planned length; does not reveal prompts |
| GET | /tiers?locale=ml | No | Localized rarity policy and reactions |
| POST | /daily/start | Yes | Start or resume; optional locale |
| POST | /daily/answer | Yes | Submit answer with challenge ID and position |
| POST | /daily/pass | Yes | Pass the current prompt |
| POST | /daily/report | Yes | Report an unresolved answer, optional source and note |
| GET | /daily/scorecard?date=YYYY-MM-DD&locale=ml | Yes | Scorecard; date/locale optional |
| GET | /streak | Yes | Current and longest streak |
| GET | /history?limit=14&before=YYYY-MM-DD | Yes | Own lifetime daily stats and completed dive summaries; optional exclusive date cursor |

`GET /health` verifies the HTTP process is responding. Guest requests use the `Authorization: Bearer TOKEN` header. Do not put tokens in URLs or logs. Validation errors are 422, missing/invalid tokens 401, stale/out-of-order submissions 409, invalid report/date requests 400, oversized bodies 413, non-JSON request bodies 415, and exhausted request budgets 429 with `Retry-After`. The API never exposes the private correction queue, full answer catalog, publishing controls, session identifiers or full rarity snapshot counts. Expired personal dives can expose a bounded set of examples through the authenticated exploration endpoint. A successful report returns an acknowledgment, not other players' report details. The matcher and review rules are unchanged: aliases marked pending native-speaker review remain unresolved in strict play.

### Server configuration and limits

Default private files are under `build/`; use environment variables `TEAKADAI_DATA`, `TEAKADAI_RARITY_DB`, `TEAKADAI_REVIEWS_DB` and `TEAKADAI_SESSIONS_DB` to configure them on the server. Restart the app to load an updated catalog. Use separate demo SQLite files to avoid contaminating real calibration data. For a separate local frontend origin, e.g. in PowerShell:

```powershell
$env:TEAKADAI_ORIGINS = "http://localhost:5173"
```

No cross-origin access is enabled by default; configure only exact origins, with no wildcard. Requests have an 8 KiB JSON body limit and bounded field lengths. Guest creation is budgeted at 20 per socket peer per hour and 120 globally per minute, reads 120 and writes 60 per guest per minute, reports five per guest per minute within the write budget. These are initial fixed-window playtest choices. Session secrets are stored only as hashes; peer budgets use a keyed digest rather than storing raw peer addresses. The local launch disables forwarded-header trust. Session tokens remain valid until revoked; losing the token loses access to the anonymous progress.

This is a **local playtest API**, not a production security or scalability guarantee. Deploy behind HTTPS with trusted proxy configuration, production traffic/availability limits, account recovery, moderation controls, abuse prevention and data backups. Anonymous guest tokens and budgets do not prevent determined multi-device or IP-rotation abuse, so do not treat the resulting calibration as representative until recruiting and validating a real cohort. The timer is server-enforced and displayed by the minimal web interface.

## Data model

- `data/manifest.json` — versioned question scope, source references, expected count and (for filmography questions) person ID, release year window, original language and eligible credit types.
- `data/answers.csv` and `data/aliases.csv` — canonical geography records and optional aliases.
- `data/films.csv` — reusable stable IDs, title, original release year, languages and format.
- `data/film_credits.csv` — mappings from film to credited person, credit type and source IDs.
- `data/film_aliases.csv` — alternate titles and spelling/review status keyed by film ID.
- `data/candidates/`, `data/candidate_reviews.csv` and `data/creator_candidate_reviews.csv` — review-only cross-checks, never used directly for accepted answers.
- `data/corrections.csv` — public, question-scoped approved correction ledger; initially empty.
- `build/rarity.sqlite3` — ignored, private calibration observations, immutable snapshots, scoring receipts, daily challenges, rounds and picks.
- `build/reviews.sqlite3` — ignored, private local reports and moderation decisions.
- `build/sessions.sqlite3` — ignored, hashed guest credentials and request budgets.
- `data/review-template.csv` — provide a question ID, an answer, intended canonical name and source when available.
- `build/catalog.json` — deterministic generated catalog. Edit the source data and rebuild. This file is ignored by Git.

Film answers are generated automatically by filtering credits within each question's scope. The same film may appear in multiple questions with a shared film ID and distinct question-specific answer IDs. Duplicate titles automatically get year-qualified display names and, when needed, languages. A bare ambiguous title asks the player to choose. Every eligible film accepts its canonical title plus the release year. Numeric punctuation such as `2.0` is preserved.

Preserve established IDs when names or spellings change. When a released challenge needs changes, create a new question version instead of silently changing prior scores. Changes to a dataset should update its expected answer count only after reconciling the source records.

## Testing and what's next

The audit and unit tests check five district counts, twelve cinema counts, each canonical name and alias, question scope, film credits, duplicate rows, missing references, unknown answers, year disambiguation, Unicode, and the candidate review pipeline. The live-query parser and HTTP transport are tested offline with synthetic result rows. Correction tests cover persistence, concurrent duplicate submissions, scope checks, approval, rejection, evidence validation, stale versions, staged aliases and new answers, privacy and the CLI. Rarity tests check the Wilson calculation, multilingual labels, cold-start behavior, vote deduplication, concurrency, exact question isolation and frozen scoring receipts. Daily round tests cover IST date boundaries, scheduling, immutability, retries, transaction rollback, concurrency, scorecards, streaks, expired rounds, frozen correction reports and Unicode CLI output. Timed-round coverage includes legacy compatibility, per-player deadlines, resume, microsecond deadline boundaries, timeout completion, midnight cutoff, and streak accounting. HTTP integration tests cover guest isolation, persistence, token revocation, request validation and rate limits, no operator endpoints, CORS, timer enforcement and private error responses. GitHub Actions runs on Ubuntu and Windows with Python 3.12, plus Windows with Python 3.13. The CLI regression suite explicitly checks native script output with UTF-8 mode disabled and a legacy Windows cp1252 output encoding.

The current catalog is an initial playtest bank with twelve filmographies. More actors, directors, composers and other categories will require source-backed additions and player feedback. Filmography reference lists can be incomplete or incorrect, and the year windows are intentional. Native-language aliases still require native-speaker review. No player frequency or popularity scores are invented. Calibration recruitment, authenticated online moderation, database hosting and the game interface are future milestones.

### Explore and local Dataset Lab

The home screen offers **Daily Dive** and **Explore** directly. The hamburger menu also opens Explore, the free Archive, journal, dive log and sound control. Explore
uses the existing practice engine: choose Regional (India) or Global (world/general) and one of nine themes and play up to seven distinct questions, excluding
today's planned or published daily prompts. A smaller theme gives a shorter dive; an empty theme is disabled.
Shared science and nature prompts appear in both Explore pools. The mixed Practice API remains available. Explore results, including their shared cards, are unranked
and never change daily results, streaks or rarity vote counts. The menu is available at the surface and results,
not while a timed prompt is active.

To investigate missing answers, enable the optional local-only Dataset Lab in PowerShell:

```powershell
$env:DRIFTED_DATASET_LAB_TOKEN = python -c "import secrets; print(secrets.token_urlsafe(24))"
$env:DRIFTED_DATASET_LAB_TOKEN
python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open http://127.0.0.1:8000/lab and paste the token printed in your terminal. The Lab defaults to disabled,
requires a local socket peer and loopback Host, and requires the token on every API request. Never enable
it on a public deployment or share the operator token. To disable it, stop the server with Ctrl+C, run
`Remove-Item Env:DRIFTED_DATASET_LAB_TOKEN`, then start the normal server.

Choose a theme or search for one prompt, test unlimited answers without a game timer, inspect
accepted/correction/ambiguous/not-found outcomes, and optionally queue a suspected gap with evidence.
Lab checks do not create rounds, votes or scores. Tests are held only in the current tab; explicit reports
enter the same private moderation queue as gameplay reports. Counts distinguish pending reports for the
current catalog snapshot from pending reports for older snapshots. Neither report counts nor answer-bank sizes
measure real coverage: use independently verified positive and negative test cases. No Lab report automatically
adds an answer. The game menu and Explore work without enabling the Lab.

### Phase 8.1 — culture migration baseline

Before changing the data architecture, run `python -m tools.culture_benchmark check`.
The frozen Indian Culture regression corpus distinguishes observed behaviour
from reviewed expectations. See [the benchmark and archive audit guide](docs/phase-8.1-culture-benchmark.md).

### Phase 8.2 — Indian Culture shadow entities

Run `python -m tools.culture_entities check` to validate the four-table
entity pilot. It preserves all legacy answer IDs, alias scopes and matcher
results; it does not replace the live catalog. See [the migration guide](docs/phase-8.2-culture-entity-pilot.md).

### Phase 8.3 — Culture membership review

Use `python -m tools.culture_memberships check` to validate staged membership
proposals and decisions. `questions`, `find`, `propose`, `review`, `list` and
`preview` support explicit editorial review and isolated catalog previews.
No verified proposal enters the live game yet. See [the membership workflow guide](docs/phase-8.3-culture-memberships.md).

### Phase 8.4 — Culture integrity and collision audit

Run `python -m tools.culture_integrity check` for frozen-table and question
fingerprints, strict/pending alias conflicts, suffix witnesses, diagnostic
Latin-fold overlaps, and provenance review queues. Add `--report phase84-audit`
to write an isolated JSON audit. Folded spellings are never accepted
automatically. See [the integrity guide](docs/phase-8.4-culture-integrity.md).

### Phase 8.5 — Culture migration validation

`python -m tools.culture_validation check` reproduces the frozen offline
diagnostic and synthetic archive comparison. It is **not** a release
approval. `python -m tools.culture_validation release-gate` exits nonzero
while the documented activation decision is NO_GO. Use
`python -m tools.culture_validation check --report culture-validation-01`
for a new local, searchable per-case report and prioritized review queue.
See [Phase 8.5](docs/phase-8.5-culture-validation.md).

### Regional / Global Explore review
Explore's Regional and Global filters are independent of daily ranking.
For isolated gameplay with all 175 staged India-specific prompts, see
[combined regional playtest instructions](docs/india-regional-review.md).

### Global Geography review

The isolated review bank contains 40 Global Geography prompts. See [source, coverage and playtest instructions](docs/planning/global-geography-review.md). The 36 draft prompts are not activated or eligible for the shared Daily Dive.

### World Culture review

40 new Global Culture prompts are available in an isolated, unranked candidate bank. See [source evidence, coverage results and playtest instructions](docs/planning/global-culture-review.md). No changes to production or ranked rotation. The [complementary source pilot](docs/planning/culture-multisource-review.md) adds Unicode, Glottolog and National Gallery of Art records to this preview, not the live game.

### Bulk answer imports (review only)

The [reusable bulk import pipeline](docs/planning/bulk-import.md) builds an
isolated, evidence-backed bank from licensed GeoNames and Open English WordNet
snapshots. The real pilot contains 30,046 distinct settlement names in one
question and 7,557 English noun spellings in another. Sources, scope filtering,
alias collision checks and the release gate are documented; neither question
is activated in production or Daily Dive.

The [Animals & Nature bulk expansion](docs/planning/bulk-animals.md) also
uses Mammal Diversity Database v2.5 and scoped WordNet taxonomy paths to
expand five existing shared questions in a separate review catalog.

### Global content beta
The existing `python -m tools.explore_beta` launcher attaches the versioned
Global expansion and adds Words & Language, Gaming, and Literature & Fiction
without changing ranked Daily or Archive. See [Phase 12 source notes](docs/global-content.md).

### Global Explore replay and answer quality

Explore now rotates unseen and least-recently offered questions per guest,
across themes and shared pools. See [the quality pass and test results](docs/global-replay-quality.md).
To run the frozen repair cases and a distinct fresh diagnostic:

```sh
python -m tools.global_coverage
python -m tools.global_coverage --fresh
```

The fresh editorial set still falls below the release target. Player rarity is
not calibrated from this data.
