# Casual Global Explore

The expanded Global menu uses engine/casual_global.py. Geography imports its
existing curated groups. The full catalog stays available for audits, existing
answer checks and historical review. A generated question only enters play
after an editor adds its ID, family and display text to the menu.

The selection has 187 prompts before Daily reservations. The test date holds
back seven, including the expanded music genre question when its equivalent
is reserved. These numbers describe Global Explore only.

| Theme | Prompts |
|---|---:|
| Food | 22 |
| Cinema | 14 |
| Music | 10 |
| Geography | 28 |
| Nature | 14 |
| Sports | 14 |
| Science | 14 |
| Lifestyle | 19 |
| Culture | 9 |
| Language | 22 |
| Gaming | 13 |
| Literature | 8 |

Keep the first guess familiar. Avoid prompts requiring knowledge of a source
catalog, a technical subcategory or more than one simultaneous constraint.
Keep the question as specific as its answers require. Review a whole
seven-question round. The smallest themes will repeat on the second dive.
Prioritize broader banks for stories, culture and music when adding content.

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
