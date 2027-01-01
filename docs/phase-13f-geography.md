# Phase 13F — shared Geography engine

The first release expands Geography from 50 to 120 ordinary questions. There are
670 ordinary Global Explore prompts with 607,908 question–answer memberships,
including 30,027 in Geography. The 500-question Geography goal remains open.

The [shared tables](../data/geography/README.md) contain 195 countries and
33,955 named places. At startup, engine/geography.py compiles 70 rules into
11,946 memberships. A rule filters countries and selects the country, its
listed capitals and government seats, or its named populated places. The
city rules currently activate 24 country subsets. The 15 older city banks
retain their narrower scopes. The older national-capital question now uses
Astana. Aligning the two older neighbour banks reduced net membership by one.

Examples of generated coverage:

| Rule | Eligible names |
| --- | ---: |
| Sea or ocean coastline | 151 |
| Exactly three land neighbours | 28 |
| Exactly four land neighbours | 25 |
| Under 100,000 residents in 2024 | 12 |
| A land neighbour of India | 6 |

Only distinct land edges between members of the 195-state roster count.
Separately listed territories are excluded, including French Guiana as a
separate entry. The old GeoNames one-neighbour set included Cuba, and the
four-or-more set included Albania and omitted Botswana relative to this
convention. Old border prompts are rebuilt before dependent challenges.
Population bands have inclusive lower and exclusive upper limits. Identical
place names count once within each answer bank. Accent-free aliases cannot
override another canonical label. City, region and capital names remain
subject to source limitations and political or historical ambiguity.

New prompts are review-only in Global Explore. Daily, Archive and regional
selection stay separate. Each new answer uses the existing provisional
missing-signal tier. Rarity is therefore uniform within a new bank until
better estimates or measured data are available. No player votes are created.

## Verification

    python -m unittest tests.test_geography_engine tests.test_explore_rotation tests.test_global_geo_preview tests.test_phase13b tests.test_phase13e tests.test_global_content
    python -m tools.global_audit
    python -m tools.global_runtime_smoke

On a built beta the structural audit found zero missing sources, empty banks
or ambiguous reviewed labels. The isolated HTTP run completed 84 dives and
60 checks. In a separate simulation, all 100 seeds exhausted the 120 ordinary
Geography prompts before repeats. Challenges and daily reservations can change
the available pool. Similar question types can still appear in one dive.

Cross-checks include prior GeoNames sets, explicit country references,
boundary values, aliases, near misses and same-name places. The old 13D
and 13E diagnostics remain at 112/180 and 45/60 recognized respectively.
They do not measure the new prompts. Independent human validation and a
fresh player benchmark remain pending.
