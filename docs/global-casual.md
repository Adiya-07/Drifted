# Casual Global Explore

The expanded Global menu uses engine/casual_global.py. Geography imports its
existing curated groups. The full catalog stays available for audits, existing
answer checks and historical review. A generated question only enters play
after an editor adds its ID, family and display text to the menu.

The selection has 243 prompts before Daily reservations. The test date holds
back seven, including the expanded music genre question when its equivalent
is reserved. These numbers describe Global Explore only.

| Theme | Prompts |
|---|---:|
| Food | 22 |
| Cinema | 14 |
| Music | 24 |
| Geography | 28 |
| Nature | 15 |
| Sports | 15 |
| Science | 15 |
| Lifestyle | 30 |
| Culture | 22 |
| Language | 22 |
| Gaming | 14 |
| Literature | 22 |

Keep the first guess familiar. Avoid prompts requiring knowledge of a source
catalog, a technical subcategory or more than one simultaneous constraint.
Keep the question as specific as its answers require. Review a whole
seven-question round. Each theme now has at least two full rounds when all prompts are available. Daily reservations can shorten a rotation.

## Phase 15B shared answers and blind recall

Inventory remains at 592 active IDs. Keep all 18 paused IDs out of rotation
until independent evaluation. The 95/100/99 targets apply to valid first
matches, obvious first matches and invalid rejection respectively.

- `data/global-content/title-series.tsv` defines game groups, animated movies
  and reviewed title variants. A #number marker permits the digit form of a
  specific Roman sequel. Other numbers cannot be inferred. A reviewed movie
  with "Film" before its subtitle also accepts "Movie" in that position.
- `engine/explore_titles.py` carries game titles from eight narrower banks
  into the general game bank, and editorial animated titles into the general
  film bank. It skips conflicts, keeps existing IDs and rewards, and uses
  the neutral 50-point tier for new parent memberships. There is no reverse
  transfer. A series with several matching titles needs explicit selection.
- `engine/everyday_modifiers.py` compiles allowed quantities against each
  question's labels, so a pair of blue socks can resolve to Socks while a
  picture of blue socks cannot. The compiled rules affect study fingerprints.

Run `python -m tools.answer_reliability --transfer` to reproduce the separate
editorial sample. It includes 49 positives across eight questions, including
the paused animation bank, after removing one repeated case. The developer
chose the guesses after implementation and familiar examples can overlap the
review data. Direct matches improved from 15 to 25. The older diagnostic now
has 112 of 117 direct canonical matches after targeted repairs and is a
regression set. Four accepted labels differ from the expected canonical text.
No independent player accuracy claim follows from either set.

### Offline volunteer test

Run these from the project root after the expanded beta is built.

```sh
python -m tools.blind_recall Drifted-First-Guesses.html
python -m tools.global_playtest summarize
python -m tools.global_player_review prepare
python -m tools.global_player_review evaluate
```

The first command generates a questionnaire that works without a server.
Open the exported file in a browser. Invite each consenting volunteer to play
once. It randomizes 14 active prompts, reveals no answers and makes no upload.
Participants may close the page or discard their responses. If they choose
to return their downloaded JSONL files, place them in the ignored directory
`local-playtests/global/` before the summary and preparation steps. Never
commit receipts. Keep developer examples and owner pilots outside that folder.

Have an independent reviewer complete the private packet before evaluation.
The reviewer must have permission to see the guesses. Receipts are bound to
the exact catalog. Re-export after data edits. A session ID does not prove a
distinct participant. Twenty complete sessions yield 280 nonblank guesses
only if nobody skips. This focused study alone cannot validate the entire menu.

## Phase 15 answer reliability

The expanded Explore beta applies `data/global-content/review-15.tsv` after the
pinned packs. Each row explicitly names the questions where a title or answer
belongs. An existing answer keeps its ID and estimate. New answers use a
question-specific ID and provisional editorial estimate. Variants map to the
same answer within each prompt. Only explicitly listed spellings are promoted
in the beta. These additions are editorial and need independent review,
including the regional spellings. No player counts are generated.

The animation bank grew from 403 to 767 entries. The general game bank grew
from 17,431 to 17,522. Gaming memberships and shortcuts are separately scoped
by genre and platform. Shared everyday modifiers now cover descriptions like
wireless earbuds. Toy cars are distinct objects, and fresh flowers are valid
party decorations without becoming valid paper objects.

### Rotation and review

The expanded menu contains 243 Global and 377 Regional prompts. Counting
shared IDs once gives 592 before Daily reservations. See `engine/explore_review.py`
for all 18 paused IDs. Fifteen Regional banks missed five initial direct
probes each. The animation prompt matched one of fourteen additional titles
during development. Fighting and sports games each matched one of five later
probes. These are editorial decisions based on small samples. The paused banks
remain available for checks. The Indian animated bank also initially missed
five probes and received additional memberships in the rebuild. Its coverage
still needs review. Retest paused IDs with new cases before restoring them.

### Reproducing the audit

After building the beta, run the following from the repository root.

```sh
python -m tools.answer_reliability
python -m tools.answer_reliability --diagnostic
python -m tools.global_coverage --everyday-descriptions
python -m tools.global_runtime_smoke
```

The regression file covers 610 original prompts with one first-choice
guess, at least one additional guess and a negative per prompt. Extra title
probes make the overall rate sensitive to games and animation. The implementer
wrote guesses from prompt text, inspected matches, recorded canonical names
and used the cases to repair the banks. The first-choice label is a proxy
for obviousness. The active regression run recognized 1,311/1,314 directly
including 592/592 first choices. No negative was directly accepted out of
592. Seven triggered suggestions. Most negatives are easy. KSRTC, Phoenix
Marketcity and Ronaldo remain unresolved. Interpret this as regression
coverage only. The 47 descriptive guesses from 14C are also repaired cases.

The separate diagnostic compares the same 117 positive and 16 negative cases
across 16 targeted prompts including paused IDs. Three repeated title guesses
were excluded by normalized question and guess. Direct matches went from
43/117 on commit 844943a to 68/117. One additional suggestion matched the
expected identity after changes. All 16 negatives avoided direct acceptance.
The implementer knew the catalog when writing this sample. The sample has no
obviousness labels and cannot certify any release threshold.

### Independent evaluation

Export an answer-free prompt list for independent reviewers. The export excludes
paused prompts. Keep player responses private and use a separate file for
adjudication. Do not put identities or contact information in fixtures.

```sh
python -m tools.answer_reliability --prompts /tmp/drifted-prompts.tsv
python -m tools.answer_reliability --cases /tmp/independent.tsv
```

Use tab-separated columns `question`, `kind`, `guess`, `expected` in that
order. The first column contains the question ID. Mark the kind as `obvious`,
`valid` or `invalid`. Supply the expected canonical name for positive answers,
including missing ones. Leave it blank for invalid answers. Decide obviousness
and validity without looking at matcher output. The tool checks normalized
uniqueness within each prompt and requires all three kinds for every active
prompt. It exits unsuccessfully for incomplete coverage or results below 95%
direct correct positives, 100% obvious or 99% invalid rejection. Confirmations
never count as direct matches. A passing numeric result cannot establish who
authored the file or how representative it is.

## Shared everyday knowledge

Phase 14C adds 32 Global prompts. Music, Culture and Literature now each
support three full seven-question dives from a fresh history, including
the two possible music reservations tested together. This does not guarantee
a different set of questions forever.

- `data/global-content/everyday-prompts.tsv` lists each reviewed question,
  its theme and its rotation family. The key identifies a relation such as
  material (wood), location (library), activity (listen) or situation (lost).
- `data/global-content/everyday-facts.tsv` stores 1,552 canonical entities.
  Each row links one answer to one or more prompts. For example,
  `wood:common` and `beat:familiar` score Chair differently. Of the entities,
  466 appear in multiple prompts. These links compile into 2,531 memberships
  and 3,696 additional spellings across the new banks.
- Separate aliases with a vertical bar. A plain alias works on every linked
  prompt. Prefix a local variant with its prompt key and an equals sign, as
  in `wake=phone ringing`. Keep descriptive groups limited to appropriate
  entities. Material prompts also accept their own material adjective.
- Add scoped positives and negatives in `tests/fixtures/everyday_guesses.tsv`.
  Run `python -m unittest discover -s tests -p "test_everyday*.py"` and
  `python -m tools.global_runtime_smoke`. Keep the same prompt key and canonical
  spelling to preserve the answer ID. Scope-specific variants, scores and
  modifier changes are included in compiled question fingerprints.

The first 28 prompts accepted 213/224 editorial guesses before fixes.
A more descriptive follow-up accepted 35/64 directly. After repairs, another
round spanning all 32 prompts accepted 47/54 after excluding ten repeats.
All these cases have since become regression tests. The samples differ
in difficulty and were written by the implementer. Real-player accuracy
remains unknown.

### Checking descriptive answers

A follow-up set contained 60 guesses after excluding exact normalized repeats
from the regression fixture. Before edits, 37 were accepted, two prompted
confirmation and 21 were missed. These are now regression cases. Descriptions
such as "plastic bottle" apply only where reviewed, so using a bottle as a
drum does not make plastic an acceptable answer to the glass prompt.

Run `python -m tools.global_coverage --everyday-descriptions` for a separate
47-guess diagnostic across 31 prompts. Add `--beta-data build/beta/data` to
check the beta catalog. This sample excluded 17 normalized repeats. Before
fixing the baseball bat mapped to Cricket bat, 28 guesses matched the right
identity directly, one had a correct suggestion, one matched the wrong
identity and 17 were missed. After splitting the two answers, 29 match
directly and one needs confirmation. All 31 negated guesses avoided direct
acceptance, although seven triggered suggestions. These simple negatives
do not measure rejection of plausible wrong answers. The author chose the
expected identities after inspecting responses. Treat the sample as an
editorial diagnostic, not independent validation.

### Phase 14C rarity review

The expansion uses reviewed animal group names to recognise specific subtypes.
Only approved sources qualify, common exceptions keep their earlier fallback,
and specificity alone never earns Trench. Sign language transfers reuse their
source estimates with a prompt adjustment. Animated movies and Indian cities
received additional editorial review. These are provisional gameplay choices.

The structural reward audit flagged 25 of 610 distinct prompts at 90% or more
of their answers in one tier, down from 33 of 578. None of the 246 Global
menu prompts crossed this threshold. Indian cities still have 2,930 of 3,707
answers at 50 points. Do not infer calibrated rarity from tier spread.

## Original everyday prompts

The 27 original prompts in data/global-content/everyday.json include five
everyday life questions, five celebration and tradition questions, six
reading and story questions, four music questions, three gaming questions
and one each for Cinema, Science, Sports and Nature. Each row starts with
the display answer followed by accepted variants. Variants share an answer
ID and a provisional editorial tier. The catalog contains 2,546 memberships
and 4,665 additional labels for these questions. No player counts were
generated. Avoid treating editorial tiers as measured player frequency.

The matcher accepts one leading article or possessive on these questions
when the remaining phrase resolves to a listed answer. For example,
“a pencil” resolves to “Pencil” and “not a pencil” does not. Location prompts can recognize “in the park” as “park”.
The lateness prompt accepts phrases such as “because I missed the train”.
The playground prompt accepts “a game of catch”. These shortcuts apply
only to their specific questions and never discard a negation. Open-ended questions can still miss valid guesses.

The first editorial run matched 144 of 160 positives. The six requested
prompts had 15 cases each, and each additional prompt had five. After
repairs these guesses and 20 negative controls became a regression fixture
in tests/fixtures/everyday_guesses.tsv. Run python -m unittest tests.test_everyday
to check the fixture, unique labels, scores and scope.

A follow-up editorial check found 46 of 80 valid guesses on the original
20 prompts and 76 of 84 on the seven additions. After the first repairs,
a separate wording check matched 97 of 108 valid guesses and directly
accepted none of 27 negative examples. All 11 misses were then addressed.
The fixture includes the distinct positive examples for future regression
testing. These are small editorial samples, not blind player measurements.

### Phase 14A wording rules

Eight prompts allow up to two adjectives from distinct groups in
`engine/everyday_modifiers.py`. Each rule targets named answers within one
prompt. A full match always wins. For example, “a wooden chair” scores as
Chair while “an old rocking chair” scores as Rocking chair. Unknown words,
negations and trailing text cannot be dropped by these rules. Aliases share
the answer ID and points, including in multiplayer. The compiled rules are
part of the question fingerprint, so earlier study rows cannot silently
calibrate changed banks. Ranked Daily and Archive use the base matcher.

A 40-guess editorial wording check included one existing fixture phrase.
Excluding that repeat, direct matches went from 5/39 to 33/39 on the first
pass. Six further repairs brought the regression set to 39/39. All 40
are now in the fixture. These examples were written by the implementer
and cannot establish independent player accuracy.

Board games, card games and game genres appear in Gaming. Sports equipment
appears in Sports. Fairy tales, epics and mythology appear in Literature.
These are display assignments. The player study retains original question
fingerprints and summarizes by menu theme. Historical prompts outside the
menu remain readable under their original themes.

## Checks

Run the expanded beta build, then run `python -m tools.global_runtime_smoke`.
The smoke test checks menu counts, themed and mixed dives, and answer checks.
It exercises some historical banks by ID even though players cannot draw them.

The initial 60-prompt editorial sample (five per theme) had 56 direct positive
matches before the last repairs. None of 60 incorrect guesses was accepted
directly. Cameraman, saree, Roblox and Temple Run missed. The corrected
sample is now a regression fixture in tests/fixtures/casual_global_guesses.tsv.
The negative examples are mostly easy to reject. This sample cannot estimate
real-player accuracy, rarity or enjoyment. Collect new blind responses with
`python -m tools.global_playtest collect` before claiming improvement.

## Phase 14B provisional scoring

The expanded Explore catalog uses `engine/explore_priors.py` for the seven
playable generated Geography prompts, gaming platforms and the shared ant
bank. No guesses or player counts are generated. The UI labels these rewards
as estimates. Internal tier keys map to Obvious (common, 10), Familiar
(familiar, 25), Uncommon (rare, 50), Rare (deep_cut, 75) and Trench (kodi, 100).

- The coastline prompt starts with within-bank population ranks from the
  pinned 2024 country table. Editorial adjustments account for places such
  as Australia and the Maldives. Population alone is a weak proxy for recall.
- Flags, capitals, shared currencies, platforms and ants use prompt-specific
  editorial groups. Unassigned answers keep the middle tier.
- Indian cities reuse the regional India city estimates when canonical names
  match after accent folding and the source tier is unambiguous. This comparison
  never adds an accepted spelling or transfers regional player counts. Explicit
  edits take precedence. In the full beta, 2,930 of 3,707 city answers receive
  the middle tier. Further calibration needs independent recall data.

All variants of an answer share the canonical ID and reward. Existing study
receipts are fingerprint-bound. A changed tier map changes the fingerprint,
so older receipts for these questions must not be silently reused.

Run `python -m tools.global_audit` after building the beta. The
`playable_rewards` section checks Global and Regional Explore before Daily
reservations, counting shared IDs once. The command fails for missing,
invalid or uniform estimates in playable banks. It also lists prompts where
at least 90% of answers share one tier for review. This metric counts answer
entries, not guesses. The HTTP smoke test checks exact rewards, aliases,
estimate provenance and zero observations on a fresh database.

### Phase 18 recognition and replay audit

Explore resolves exact local labels first. A reviewed subtype can inherit a
broader answer's ID and tier in selected contexts. A train ticket in a pocket
can count as Ticket, while the bookmark bank retains Train ticket. Quantity
matching uses explicit plural forms and checks noun identity before removing
reviewed modifiers. Regional names are reviewed aliases per question. Avoid
unrestricted transliteration, adjective stripping and sequel conversion.

Run these from the repository root with the expanded beta data available.

| Command | Purpose |
| --- | --- |
| `python -m tools.answer_reliability --stress` | 87 authored cases across 15 prompts |
| `python -m tools.answer_reliability --followup` | 46 additional cases across 12 prompts |
| `python -m tools.answer_reliability --transfer` | Prior 49 valid cases, including paused animation |
| `python -m tools.phase18_audit` | Prompt duplication, bank overlap, size and simulated rotation |

The stress sample was prepared before the matcher edits. Direct recognition
went from 37/57 to 54/57 and then 57/57 after specific repairs. The previous
transfer fixture went from 25/49 to 47/49 strict matches. Its two other
accepted labels differ from the expected text. Both suites are regression
checks. The follow-up was written after implementation by the same author and
excluded from repairs. It moved from 13/34 to 21/34 direct matches, including
5/12 to 9/12 obvious. One additional correct suggestion needs confirmation.
“my maths textbook” returned Maths book instead of Textbook and counts as a
strict miss. All 30 stress and 12 follow-up negatives were rejected without
suggestions. These small samples cannot certify the release thresholds.
The fixture checks enforce disjoint normalized question/guess pairs against
the Phase 15 TSVs. Independent editorial and player review remain pending.

The audit simulates 100 seven-question dives per theme with separate histories
and a fixed seed before Daily reservations. It finds no adjacent ID repeats
in either menu. Of 8,400 Global slots, 2,432 repeated a family within a dive.
The available family counts force at least 1,800 of those repeats. The
remaining 632 also depend on how often individual families can supply fresh
questions. Family tags vary across menus, so compare the results within each
theme. Review 3 Global and 13 Regional pairs with at least 50 percent Jaccard
overlap of normalized canonical names. Overlap alone does not prove duplication.

Study receipts are snapshot-specific. Keep the previous offline form with
commit ad9a3500 for analysis of that version. For a new study generate a
separate form with `python -m tools.blind_recall Drifted-Phase18.html`.
Keep participant files private and separate by version. Rarity remains provisional.
