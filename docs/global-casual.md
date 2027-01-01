# Casual Global Explore

The expanded Global menu uses engine/casual_global.py. Geography imports its
existing curated groups. The full catalog stays available for audits, existing
answer checks and historical review. A generated question only enters play
after an editor adds its ID, family and display text to the menu.

The selection has 207 prompts before Daily reservations. The test date holds
back seven, including the expanded music genre question when its equivalent
is reserved. These numbers describe Global Explore only.

| Theme | Prompts |
|---|---:|
| Food | 22 |
| Cinema | 14 |
| Music | 14 |
| Geography | 28 |
| Nature | 14 |
| Sports | 14 |
| Science | 14 |
| Lifestyle | 24 |
| Culture | 14 |
| Language | 22 |
| Gaming | 13 |
| Literature | 14 |

Keep the first guess familiar. Avoid prompts requiring knowledge of a source
catalog, a technical subcategory or more than one simultaneous constraint.
Keep the question as specific as its answers require. Review a whole
seven-question round. Literature, Culture and Music now have two full rounds
each when all prompts are available. Daily reservations can shorten a rotation.

## Everyday prompts

The 20 original prompts in data/global-content/everyday.json include five
everyday life questions, five celebration and tradition questions, six
reading and story questions, and four music questions. Each row starts with
the display answer followed by accepted variants. Variants share an answer
ID and a provisional editorial tier. The catalog contains 1,812 memberships
and 3,244 additional labels for these questions. No player counts were
generated. Avoid treating editorial tiers as measured player frequency.

The matcher accepts one leading article or possessive on these questions
only when the rest of the input is a complete listed label. For example,
“a pencil” resolves to “Pencil” and “not a pencil” does not. Other wordings
must be added explicitly. Open-ended questions can still miss valid guesses.

The first editorial run matched 144 of 160 positives. The six requested
prompts had 15 cases each, and each additional prompt had five. After
repairs these guesses and 20 negative controls became a regression fixture
in tests/fixtures/everyday_guesses.tsv. Run python -m unittest tests.test_everyday
to check the fixture, unique labels, scores and scope.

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
