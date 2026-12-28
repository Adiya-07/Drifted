# Phase 8.2 — Indian Culture shadow entity pilot

Baseline: main commit `20fe56bce841c7d8813957fbc6bfb8688004fd9f`.
The pilot is deliberately **not** a production data source. The API, score
and rarity code, question selection, archive receipts, gameplay CSVs and
player database are unchanged. Only Indian Culture is migrated.

## Four CSV tables

All files are in `data/entity-pilot/culture/`.

- **entities.csv**: stable internal ID, preferred label, optional Wikidata
  QID, identity status, original anchor answer ID and inherited sources.
  The initial ID is derived once from a legacy ID, not from a changing name.
  Do not regenerate IDs when editing labels or adding new memberships.
- **memberships.csv**: question/version, entity ID, original answer ID and
  display label, sources, status, evidence and review provenance.
  `legacy_inherited` preserves eligibility from the old catalog; it does not
  mean somebody independently revalidated the answer in this phase.
- **aliases.csv**: stable spelling ID derived from the entity and exact
  spelling, with one assertion per existing legacy membership. Multiple
  assertions may share an alias ID. Each assertion retains the legacy
  review basis and its own source/evidence, so linking two entities does
  not automatically make their spellings valid in both questions.
  Language is `und` (undetermined); script is inferred from Unicode
  names (ISO 15924 tags, with local sentinel `Zmix` for mixed scripts).
  Kind is `legacy_variant`, not a guessed translation or transliteration.
  Unknown historical reviewer/date fields remain blank. Pending native
  reviews are not promoted. Correction-report provenance is preserved.
- **sources.csv**: exact existing source registry records and explicit
  license fields. Existing records do not establish per-item licensing;
  license IDs remain blank, status `not_recorded_review_required`.
  No new commercial-use clearance is claimed.

`identity-links.csv` is a separate editorial decision ledger (not a
runtime table). There are 143 links corroborated by the same existing
item record, and 83 conservative editorial links between equal labels in
compatible prompts (festivals, dances and temples). They use existing
evidence and are not a new independent factual audit. No QIDs are guessed.
Unresolved overlaps, including homonyms, are not automatically merged.
The rule is explicitly limited to equal normalized names and distinct
questions; no fuzzy or chained identity merges. Different labels for the
same object can remain separate until a future reviewed link.

## Migration result

| Metric | Count |
|---|---:|
| Indian Culture questions | 40 |
| Original question-answer memberships | 2,045 |
| Distinct provisional entity IDs | 1,819 |
| Entities shared across questions | 178 |
| Duplicate entity rows consolidated | 226 |
| Question-scoped alias assertions | 1,897 |
| Unique entity + spelling IDs | 1,630 |
| Inherited reviewed alias assertions | 1,884 |
| Pending native-review alias assertions | 13 |
| Alias assertions with item-level evidence | 1,459 |
| Source registry records | 85 |
| Unresolved normalized-name overlap groups | 172 |

The 172 overlap groups are review candidates, not a claim that every one
is a duplicate. For example, Tamil the language and Tamil the script
must stay distinct. Assertions without item evidence have the narrower
`answer_reference_only` provenance label. A reviewed legacy alias is not
necessarily a native-speaker-verified alias.

## Repeatable checks

Run from the repository root after installing requirements:

```powershell
python -m tools.culture_entities check
python -m tools.culture_benchmark check
python -m unittest discover -s tests -p test_culture_entities.py -v
```

The check reconstructs a shadow catalog from the new tables, keeps
non-culture questions and question metadata intact, and requires equality
of the complete catalog, all 172 question fingerprints, all 4,642 frozen
matcher results, and deterministic seed rows. It also guards original IDs,
source evidence, scope and review status. The frozen golden controls are
not a new independent coverage measurement. Known baseline bugs are
intentionally preserved rather than hidden by changing the golden file.

To inspect unresolved overlaps without approving them:

```powershell
python -m tools.culture_entities check --candidates build/culture-identity-candidates.json
```

`seed` is a one-time migration command: it refuses to overwrite any
existing pilot tables. The committed table files are the pilot inputs; the
strict seed-equality check is a migration gate, not the eventual content
editing workflow. The next phase must explicitly define reviewed updates
and membership proposals before removing this gate. Never bypass it by
regenerating the original matcher benchmark.

Archives are protected through preserved legacy answer IDs, question
fingerprints and the existing Phase 8.1 synthetic archive tests. Actual
local archive receipts can be audited again with the Phase 8.1 guide.
No private player data is included in this pilot.

## Next

Phase 8.3: reviewed membership changes and a staged projection workflow;
no rule-generated membership may silently become a live answer. Add
collision/provenance checks and independent comparison before a production
switch. Data research, licensing review and native-speaker testing remain
necessary. Rarity statistics must stay question-specific and count
spelling variants toward the same canonical identity.
