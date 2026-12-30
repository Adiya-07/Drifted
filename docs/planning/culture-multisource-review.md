# Complementary World Culture sources — pilot (29 December 2026)

The existing Wikidata bank remains the base. This pilot adds three independently
published factual datasets, covering six of the 40 World Culture prompts.
It does **not** reproduce a competing game's question bank or tiers.

| Source | Data used | Licence | Records projected |
|---|---|---|---:|
| Unicode 17.0.0 UCD | Script property names, not technical codes | Unicode License V3 | 172 |
| Glottolog 5.4 CLDF | Individual languages, top-level language families, sign languages | CC BY 4.0 | 1,347 |
| National Gallery of Art | Accessioned painting/sculpture titles, no images or provenance prose | CC0 | 141 |

The source files, exact upstream Git blob identifiers, retrieved-input SHA-256
digests, projected-row digests and original licence notices are documented in
[culture-multisource/manifest.json](culture-multisource/manifest.json).
The Unicode extract is the complete script property subset; the Glottolog
extract is the first 4,000 physical lines and the NGA extract is the first 1,800
physical lines, dropping the incomplete trailing CSV record. These are
bounded pilot extracts, **not** unbiased or complete datasets. No rarity
inference is made from record order or dataset size.

Attribution:
- Unicode, Inc., Unicode Character Database v17.0.0, © 2025 Unicode, Inc.;
  [Unicode data licence](https://www.unicode.org/license.txt).
- Hammarström, Harald & Forkel, Robert & Haspelmath, Martin & Bank, Sebastian.
  2026. *Glottolog 5.4*. Leipzig: Max Planck Institute for Evolutionary
  Anthropology. [Glottolog](https://glottolog.org);
  [CLDF 5.4 release](https://doi.org/10.5281/zenodo.24101243);
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- [National Gallery of Art Open Data Program](https://github.com/NationalGalleryOfArt/opendata),
  [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

Drifted filters records, reformats factual English names, and adds explicit
script-name variants. Licences and full notices accompany the derived data.
No artist descriptions, images, recordings, third-party game answers,
or creative content are imported. Actual production data still requires
membership/identity and licence review.

## Pilot results

| Prompt | Added playable names | Added aliases |
|---|---:|---:|
| Human languages | 1,043 | 0 |
| Language families | 205 | 0 |
| Sign languages | 17 | 0 |
| Scripts | 137 | 140 |
| Paintings | 103 | 0 |
| Sculptures | 18 | 0 |
| **Total** | **1,523** | **140** |

126 source records matched existing playable spellings (this does not
assert the underlying real-world entities are identical).
28 candidate collisions were quarantined. The combined preview contains
10,098 canonical memberships and 5,782 aliases. All 280 previously repaired
positive controls remain recognized. The previously frozen 40-input sample
moves from 22 to 23 direct matches: **57.5%**, so release remains NO_GO.
This sample was already examined before selecting the new sources and
should not be represented as fresh independent validation. Growth in the
number of obscure language names does not establish better recognition
for ordinary players.

## How to run and extend

Use the existing World Culture preview command with a fresh output folder:

```bash
python -m tools.global_culture_preview --out build/global-culture-multisource
```

The preview report includes both baseline and supplementary diagnostics,
coverage deltas, question-level merge counts and every quarantined record.
The builder registers source metadata in the isolated catalog. Exact names
with existing owners are preserved; candidate aliases are rejected if they
conflict with existing or proposed owners. No fuzzy identity merging occurs.
Every answer remains review-only, with provisional rarity, and no changes
are made to Daily, Archive or the live data directory.

To reproduce the projections, provide the exact pinned Unicode data file,
the two CSV slices and their upstream licence notices under the filenames
in the manifest and run:

```bash
python -m tools.culture_sources --raw-dir build/culture-multisource-cache --out build/culture-multisource-reprojected
```

Collection in this session used official GitHub repository file reads;
Unicode/NGA/Glottolog source versions and byte digests are pinned. An updated
dataset needs a new reviewed manifest/digest, not silently reusing these
source assertions. The adapter functions and merge contract can be reused
for later source revisions and additional themes. New source types require
a licence notice, explicit membership filter, stable source ID, collision
tests and independent coverage controls.

Next: prioritize broad, familiar names from specialist collections for
festivals, architecture, monuments, folklore and art techniques, rather
than inflating the already large language banks. Expand source support
before the next independent player trial.
