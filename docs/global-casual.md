# Casual Global Explore

The expanded Global menu uses engine/casual_global.py. Geography imports its
existing curated groups. The full catalog stays available for audits, existing
answer checks and historical review. A generated question only enters play
after an editor adds its ID, family and display text to the menu.

The selection has 214 prompts before Daily reservations. The test date holds
back seven, including the expanded music genre question when its equivalent
is reserved. These numbers describe Global Explore only.

| Theme | Prompts |
|---|---:|
| Food | 22 |
| Cinema | 15 |
| Music | 14 |
| Geography | 28 |
| Nature | 15 |
| Sports | 15 |
| Science | 15 |
| Lifestyle | 24 |
| Culture | 14 |
| Language | 22 |
| Gaming | 16 |
| Literature | 14 |

Keep the first guess familiar. Avoid prompts requiring knowledge of a source
catalog, a technical subcategory or more than one simultaneous constraint.
Keep the question as specific as its answers require. Review a whole
seven-question round. Each theme now has at least two full rounds when all prompts are available. Daily reservations can shorten a rotation.

## Everyday prompts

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
  edits take precedence. In the full beta, 3,001 of 3,707 city answers receive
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
