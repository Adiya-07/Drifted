# Phase 13E — automated Global Explore expansion

The isolated beta loads a pinned offline pack after the existing Global overlay.
Restart the beta with `python -m tools.explore_beta` after updating. An existing
compatible beta directory works. The API and audit use the same loader. The
ordinary Daily and Archive catalog stays separate. Shared questions also have
the new answers when played through the regional Explore pool.

## Measured results

| Global Explore | Before | After |
|---|---:|---:|
| Active prompts | 600 | 600 |
| Canonical question–answer memberships | 582,354 | 595,963 |
| Phase 13E targeted recognition | 34/60 | 45/60 |
| Phase 13D broader regression | 111/180 | 112/180 |
| Direct false accepts on the two sets | 0/216 | 0/216 |

The net additions include 12,838 Nature, 453 Lifestyle, 162 Culture and
156 Food memberships across 39 prompts, plus 25,358 aliases. One species
can count in multiple questions. The audit reported zero missing sources,
empty banks or normalized label conflicts. An isolated API run completed
84 dives and 43 membership checks. No player responses were collected.

The targeted sample used 12 broad questions chosen for relevance to the
planned expansion. It was frozen before inspecting source-bank answers and
running the importer. The developer selected both test cases and expansion
rules. This sample is deliberately narrow and may overlap older specialist
diagnostics. It cannot establish independent accuracy across the game.
The final outcome included 45 direct expected identities, six other direct
identities needing review, five misses and four other suggestions. The
broader 13D set still had 56 misses, ten direct identity reviews, two other
suggestions and six advisory suggestions on negatives. Neither test reached
95%. No automated tests supply evidence of actual player popularity.

## Sources and scope

- Mammal Diversity Database v2.5, American Society of Mammalogists,
  [release](https://zenodo.org/records/21654811), CC BY 4.0. The adapter
  filters extinct, flagged, domestic and human records, reserves ambiguous
  names, and selects eight narrower groups by explicit family or order.
- Open English WordNet and Princeton WordNet. The animal adapter follows
  lexical hypernym paths with exclusions for ambiguous terms, ranks, roles
  and life stages. Lexical classifications can still contain mistakes.
  Food and Lifestyle use the two previously reviewed WordNet selections
  under docs/planning/global-wordnet. Attribution and license texts are in
  docs/licenses/open-english-wordnet-LICENSE.md and
  docs/licenses/open-english-wordnet-WNDB_License.txt.
- Narrow categories contribute selected canonical labels to broader questions
  with the original evidence. These rules include individual named sign
  languages, selected desserts, garments, footwear and headwear. They use
  direct source rows only. Category suffix rules require editorial review
  before extending to additional prompts.

Source metadata, release digests, record keys and explicit links accompany
the compressed JSON pack. The runtime validates its digest, prompt scope,
source references and label ownership before replacing any questions. A
changed scope or collision fails the load and requires rebuilding the pack.
Versions change for affected prompts, so historical receipts need separate
handling. Existing answer IDs and estimates are retained. New identities
receive the standard provisional missing-signal tier (`rare` internally).
They have no measured rarity. The pack stays limited to the Explore beta.

## Rebuild and inspect

Use a built beta, PyYAML and the two pinned files described in
[the animal pilot](planning/bulk-animals.md). The animal YAML must have the
filename noun.animal.yaml. The generator reads the base beta without the
expansion. Its default output is under ignored build/global-expansion/.

    python -m tools.build_global_expansion --mdd build/bulk-raw/MDD_v2.5_6904species.csv --animal build/bulk-raw/noun.animal.yaml
    cmp build/global-expansion/expansion.b64 data/global-content/expansion.b64
    python -m tools.global_audit
    python -m tools.global_coverage --phase13e-transfer --beta-data build/beta/data
    python -m tools.global_coverage --phase13d-holdout --beta-data build/beta/data
    python -m tools.global_runtime_smoke
    python -m unittest tests.test_phase13e tests.test_bulk_animals tests.test_global_wordnet_preview tests.test_global_wordnet_artifact_preview tests.test_estimates tests.test_phase13d tests.test_global_content tests.test_global_coverage

Review animal-ledger.json and animal-counts.json alongside the selected
source packs before promoting future results. The packaged data can be
inspected with engine.global_expansion.read_pack(). For an intentional
release, replace the pack and its SHA-256 in engine/global_expansion.py
together, then run the audit and tests. The rebuild in this environment
produced byte-identical output.
