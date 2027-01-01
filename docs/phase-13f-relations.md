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

## Follow-up on flag colours and currencies

Global Explore now has 801 ordinary questions and 610,495 answer memberships.
Geography contributes 251 questions and 32,614 memberships. The 22 additional
prompts cover nine flag rules, three euro rules and ten currency-name banks.

- Flag counts group shades in the archived description. Small details omitted
  by the archive remain outside the count. Saffron maps to orange, maroon to
  red, aquamarine to blue, silver to white and gold to yellow. Copper stays
  distinct. India's wheel contributes blue to the colour count. Its three
  horizontal bands also qualify for the separate band question.
- The original euro question and derived challenge use 26 primary users on
  this roster. The EU-only question has 21. Check the [Council list](https://www.consilium.europa.eu/en/policies/the-euro-facts-and-figures/)
  when updating the snapshot. EUR as the sole listed currency works for this
  snapshot. Zimbabwe lists multiple currencies. Kosovo is outside the roster.
- Currency answers collapse shared codes within a prompt. Codes are the
  identifiers in the pinned country table. Players can enter the full name,
  code or a reviewed alias. Ambiguous unit names like dollar are insufficient.
  Regional questions include secondary listings, including those in Zimbabwe.

The tests compare every currency code against its corresponding full name,
check that each country belongs to exactly one colour-count bank, and distinguish
primary euro users from euro-area members. The 100 seeded rotations covered
3,600 simulated Geography dives without early repeats. These checks do not
estimate recognition for previously unseen player guesses.

## Flag symbols, capital initials and country relationships

The next 64 prompts bring Geography to 315 questions, including 265 generated
banks. The six-answer minimum still applies. The new banks include

- 13 capital initials. Test each seat and alias separately. Peking qualifies
  for P and Beijing for B. Both point to the same city in unrestricted banks.
- Four flag symbols from the archived descriptions. These include named
  details in emblems, and may miss details that the text omits.
- Four currency rules. One counts currency codes across distinct country
  records and emits only codes listed at least twice. Another checks for
  shared currencies across a land border. Secondary listings count.
- Eleven language and Pacific questions. English and Spanish use first
  position in the archived language list for the Americas. French and Arabic
  use explicit official tags for Africa. These are snapshot conventions.
- 27 additional single-country border prompts and five compound neighbour
  rules. No two roster countries have six common neighbours, so the group
  prompts require borders with at least two of three named countries.

The independent expected sets in the tests include all English-first and
Spanish-first countries in the Americas, the Pacific coast and both named
border groups. The source build preserves the archive's conventions. Player
recognition and rarity still require fresh human responses.

## Global Explore selection

The 315 ordinary Geography banks describe the development catalog. Only the
28 prompts in engine/casual_geography.py enter regular Global Explore. Daily
reservations can temporarily reduce this count. Mixed dives and the voluntary
Global playtest use the same selection. New generated banks stay out of play
until explicitly selected. Keep full-catalog audits and historical answer
checks separate from the number of questions players can draw.

Use short prompts that allow a familiar first guess and leave room for unusual
answers. Avoid exact numeric thresholds, administrative classifications and
multiple simultaneous conditions. Prefer a broad topic over several small
variations of one rule. Review complete seven-question dives before promoting
more banks. Automated tests cover selection and rotation. They cannot establish
whether a round is fun.
