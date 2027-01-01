# Phase 13F Global Explore Geography expansion

The catalog now has 229 Geography questions (50 existing editorial questions
and 179 generated), with 31,960 canonical answer memberships. Global Explore
has 779 questions and 609,841 memberships. A country can qualify for multiple
questions. These counts measure coverage across banks, not distinct entities.

## How the rules work

Conditions combine with `&`, carrying their source references and population
dependency into the resulting bank. Country predicates can return either the
countries or their listed capitals and government seats. For example, the
Danube country rule includes Germany, so its seat rule accepts Berlin even
though the river does not run through Berlin. The 20 compound prompts include
a three-way filter for landlocked European countries below 10 million residents
in 2024. Tests check the 13 expected countries, all other roster entries and
their aliases, including the exact population cutoff.

## Coverage limits

- [Snapshot and rebuild instructions](../data/geography/README.md) document
  the inputs. Flags use named colours and stars in archived descriptions.
  Small emblem details may be absent. Gold counts as yellow.
- Official languages cover Portuguese by country and the EU and UN language
  lists. Membership questions use EU, EEA and end-of-2024 NATO rosters.
- Physical geography covers the Danube, Mekong, Alps, Andes, Baltic and
  Black seas and African Atlantic and Indian Ocean coasts.
- African independence groups use the first dated entry, which can describe
  a union or declaration. Undated records are excluded.
- Coordinates use one reference point. Density uses unrounded 2024 population
  divided by total area, including inland water. Currency questions follow
  the pinned names and codes.

## Verification

Run `python -m unittest tests.test_geo_relations tests.test_geography_engine`
and `python -m tools.global_runtime_smoke` with the beta catalog installed.
The catalog audit found no structural issues. In 100 seeded Geography rotations
(3,300 simulated dives), each rotation used all 229 prompts before repeats.
No dive contained more than two questions in the same family.

Prior 13D and 13E diagnostics still recognized 112/180 and 45/60 positives.
Neither directly accepted any of the combined 216 negative cases. These
fixtures do not measure the new banks. Rarity remains provisional pending
real player data. Independent human validation remains outstanding.
