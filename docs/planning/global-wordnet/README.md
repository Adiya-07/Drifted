# Global Food – WordNet review

**Review-only, not live activation.** Eight existing Global questions receive
92 additional canonical answers and 57 additional aliases. Existing IDs,
scores, frontend, production catalog and stored archive challenges are not
modified. The isolated repaired questions are versioned and explicitly blocked
from ranked publication. They remain available in unranked Explore/practice.

## Evidence

- Open English WordNet, noun.food.yaml, Git blob
  `953e1f0e94b6177eaa423e8dbb2ede6d75df2b62`.
- https://github.com/globalwordnet/english-wordnet/blob/main/src/yaml/noun.food.yaml
- Credit Open English WordNet team and Princeton University WordNet. CC BY 4.0
  and Princeton WordNet License. Full notices already retained in
  docs/licenses/open-english-wordnet-LICENSE.md and
  docs/licenses/open-english-wordnet-WNDB_License.txt.
- food.json contains selected synset members and hypernym paths; all 117 rows
  were checked against the downloaded upstream blob. No WordNet definitions
  or examples are redistributed. The marinara sauce alias is an explicitly
  marked editorial suffix variant. Only explicit same-identity alias mappings
  are allowed. Collisions are quarantined, never auto-merged.
- This is a manually selected subset, not an exhaustive import. For example,
  WordNet classifies meatloaf under bread and some prepared dishes under
  vegetables; those are excluded. No popularity or rarity is inferred from
  the taxonomy.

## Verification and local play

```bash
python -m tools.global_wordnet_preview --out build/wordnet-review
```

Use a fresh output directory (create its parent beforehand), and the existing
isolated API startup procedure with its data directory and separate SQLite
databases. Optional source reproduction: install PyYAML and pass the original
downloaded `noun.food.yaml` with `--verify-source`. The release gate remains
closed; the catalog is not automatically promoted.

Editorial regression probes: 11/43 directly accepted before, 43/43 after;
32/32 negatives not accepted; 1,262 previously known inputs unchanged.
These are targeted regression probes, not independently sampled accuracy or
player-validated coverage. Category Production Norms response data has not
been integrated; it could help estimate initial rarity, subject to licence and
population review.

## Everyday Life – artifact taxonomy

The companion review improves 16 existing Global Everyday Life questions,
covering clothing, footwear, kitchen utensils, stationery, bags, cleaning,
furniture, hand tools, headwear, jewellery, trousers, containers, appliances,
toys, fabrics and rooms.

- Upstream: [Open English WordNet artifact synsets](https://github.com/globalwordnet/english-wordnet/blob/main/src/yaml/noun.artifact.yaml), Git blob
  `3f4226e9ef38656f01a001a5340163d0b79eb802`. Same licences and attribution as above.
- `artifact.json`: 485 editorially selected synsets, source member lists and
  hypernym paths verified against the downloaded upstream file. The subset
  deliberately excludes misleading descendants, including air bags from bags
  for carrying things, powered machines from hand tools, vehicle compartments
  from rooms, brand-only and adult items from toys, and ambiguous synonyms.
- 393 new canonical answers and 195 aliases; no source-label collisions
  encountered in this snapshot. 1,635 existing recognized inputs retained.
- Targeted editorial checks: 24/105 directly accepted before, 105/105 after;
  all 64 negative controls remain unaccepted. Not a held-out accuracy sample
  or measured player rarity. No new prompts or ranked activation.

Build a combined unranked review from both packs with fresh output folders:

```bash
mkdir -p build
python -m tools.global_wordnet_preview --out build/wordnet-food-review
python -m tools.global_wordnet_artifact_preview --base build/wordnet-food-review/data --out build/wordnet-combined-review
```

Or build just Everyday Life using `--out build/wordnet-artifact-review`.
Optional source reproducibility: install PyYAML and pass the original artifact
YAML to `--verify-source`. Use the combined review's data directory with
separate local SQLite databases when playtesting. The combined packs add
485 canonical answers and 252 aliases across 24 existing questions.
The live data directory, official Daily/Archive and frontend are unchanged.
