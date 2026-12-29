# Bulk Animals & Nature — source-backed expansion

This is an extension of the [bulk importer](bulk-import.md), not a separate
question bank or production data change. It expands five **existing** shared
Animals & Nature questions inside an isolated review catalog. All existing
answer IDs and regional aliases are preserved. The five updated questions
are marked review-only and cannot be published into a Daily Dive.

| Existing question | Before | After (preview) | New answers | Added aliases |
|---|---:|---:|---:|---:|
| Wild mammals | 107 | 6,492 | 6,385 | 13,487 |
| Birds | 123 | 786 | 663 | 662 |
| Fish | 87 | 514 | 427 | 420 |
| Insects | 43 | 418 | 375 | 343 |
| Reptiles | 47 | 226 | 179 | 184 |
| **Total** | **407** | **8,436** | **8,029** | **15,096** |

## Source scope and attribution

- [Mammal Diversity Database v2.5](https://zenodo.org/records/21654811)
  (American Society of Mammalogists, 2026; DOI 10.5281/zenodo.21654811;
  CC BY 4.0). The [official GitHub mirror](https://github.com/mammaldiversity/mammaldiversity.github.io/blob/master/_data/mdd.csv)
  has the identical published MD5 `533e662fd5b8f66a5f56c191e7efac44`.
  The importer pins the release SHA-256. Of 6,904 source rows, extinct,
  domesticated, flagged, human and ambiguous-primary rows are held back
  (see individual counts in the report). Scientific and other common names
  are aliases only if the name is unclaimed by any other source species,
  including excluded species. The source's descriptions and distribution
  text are not copied. Citation, URL, licence and digest are stored.
- [Open English WordNet noun.animal.yaml](https://github.com/globalwordnet/english-wordnet/blob/main/src/yaml/noun.animal.yaml),
  CC BY 4.0 plus Princeton WordNet Licence (notices in `docs/licenses/`).
  4,646 source synsets; follow explicit hypernym paths to the verified bird,
  fish, insect and reptile roots. The importer deliberately withholds named
  obsolete/role subtrees (e.g. springtails, proturans and fingerlings),
  explicitly fossil/extinct descriptions and ambiguous source labels.
  WordNet is a lexical hierarchy, not a current species checklist. Even
  with the conservative filter, additional taxonomic and name review is
  required. Some valid names are absent from WordNet or deliberately held.
  The report and evidence ledger record actual paths and collision decisions.

The source-neutral importer now supports **existing-question expansion**:
reserve every existing canonical and alias spelling (including pending
aliases), hold record collisions rather than silently relinking entities,
and add collision-safe new entries. One explicit existing identity link
was checked for Platypus (same primary and duck-billed common name), adding
the scientific name to the original answer ID. No generic entity equivalence
is assumed. Existing scope text is checked before applying an adapter.
The published production catalog is untouched; only the isolated review
versions/fingerprints of the five repaired questions differ.

## Reproduce locally

From the repository root:

```bash
mkdir -p build/bulk-raw
curl -fL https://raw.githubusercontent.com/mammaldiversity/mammaldiversity.github.io/master/_data/mdd.csv -o build/bulk-raw/MDD_v2.5_6904species.csv
curl -fL https://raw.githubusercontent.com/globalwordnet/english-wordnet/main/src/yaml/noun.animal.yaml -o build/bulk-raw/noun.animal.yaml
python -m pip install pyyaml
python -m tools.bulk_import --mdd build/bulk-raw/MDD_v2.5_6904species.csv --wordnet-animals build/bulk-raw/noun.animal.yaml --out build/bulk-animals-review
```

The MDD adapter fails closed if the upstream mirror changes: use the archived
v2.5 CSV from the DOI instead. WordNet's hash can optionally be pinned with
`--expect-sha256` and the hash from the [recorded pilot](bulk-animals-pilot.json).
Either adapter can be used by itself. To layer the expansion over the previous
GeoNames/WordNet preview, pass `--base build/bulk-review/data`; select a fresh
output folder. Use the isolated play instructions in [bulk-import.md](bulk-import.md)
with `build/bulk-animals-review` in place of `build/bulk-review`. Navigate to
Explore → Animals & Nature. Shared prompt pool mappings remain unchanged.

## Verification and release gate

The real pilot generated 8,029 new canonical answers and 15,096 alias
entries, verified all imported input identities against the actual matcher
and preserved the 586 existing canonical/reviewed-alias checks. The 167
unaffected baseline questions have identical fingerprints. The five revised
questions were tested through the local practice API and explicitly refused
by ranked publication. The compact report includes independent editorial
positive/negative examples: 12/29 positive inputs were directly accepted before,
24/29 after; all 24 negative inputs remained unaccepted (one correction
suggestion). Five positive inputs still need review: Pygmy Slow Loris,
Blue-footed Booby, Kagu, Leafy Seadragon and Goliath Beetle. These examples are not a
representative player survey or evidence of exhaustive answer coverage.
No actual player frequency or rarity data is fabricated. Licence attribution,
scope review, real player coverage and rarity calibration remain release gates.
