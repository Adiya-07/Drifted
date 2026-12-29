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
