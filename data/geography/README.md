# Global Explore geography snapshot

The [country table](countries.json) is an adaptation of
[mledoze/countries](https://github.com/mledoze/countries/blob/881564c02938cf1fcd91bc427726c33879013391/countries.json).
The country database is made available under the [Open Database License 1.0](ODbL-1.0.txt).
The public, machine-readable derivative and transformation code are included here.
Drifted selects 195 states, restricts land edges to the roster, adds name variants
and selected government seats, separates North and South America, retains total
area in km² and combines the following population facts.

- [World Bank World Development Indicators SP.POP.TOTL](https://data.worldbank.org/indicator/SP.POP.TOTL)
  via [DataHub population](https://github.com/datasets/population/blob/e610dd48ca1c9eed941e0d5da3cb2fc284545449/data/population.csv).
  2024 estimates selected and joined by country code. Credit World Bank under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- [Vatican City State Governorate](https://www.vaticanstate.va/en/state-and-government/general-informations/population.html)
  reports 882 residents at 31 December 2024. This fills the one missing World Bank row.
- Island classifications and spelling choices come from the existing Drifted geography
  collector. Government seats include La Paz, Mbabane, Putrajaya, Sri Jayawardenepura
  Kotte and East Jerusalem in addition to supplied labels. Region, capital and border
  classifications are editorial conventions. No sovereignty claims are intended.

The separate [place table](cities.csv) credits [GeoNames](https://www.geonames.org/)
via [DataHub world-cities](https://github.com/datasets/world-cities/blob/9e0e56d9ee26f21ff46684f87061b82ee9b2a68c/data/world-cities.csv),
Lexman and Open Knowledge Foundation. Distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Drifted filters to the roster, maps country labels to codes, keeps only place names
and GeoNames IDs and sorts by code and ID. The source includes urban districts,
larger populated places and seats of government. Smaller settlements can be absent.

To reproduce, put the three linked raw exports in a directory under their original
names (countries.json, population.csv and world-cities.csv), then run
`python -m tools.build_geography RAW_DIRECTORY`. Compare both outputs under
build/geography with this directory. Source and output hashes are checked separately.
Review changes to source assumptions, update both sets of pins and version affected
questions together when refreshing the snapshot.
