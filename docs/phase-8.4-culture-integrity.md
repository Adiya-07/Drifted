# Phase 8.4 — Culture integrity, collisions and provenance

Baseline main commit: `493914d84348ad4aa7fcdea7a0d1d4ffe36eefb6`.
No gameplay data, matcher logic, alias status, question membership,
rarity model, archive score or production loader is changed by this phase.

## Frozen inventory gate

`data/entity-pilot/culture/integrity-baseline.json` records semantic
SHA-256 hashes of the five inherited CSV files (the four pilot tables
and the identity-link ledger), and all 172 question fingerprints. Row
values and order are part of the digest, platform line endings are not.
The phase 8.2 reconstruction and frozen benchmark remain mandatory;
the extra digest detects coherent changes to linked metadata that a
reconstruction alone might miss. It is a change-detection gate, not an
authenticated signature or a substitute for Git code review. There is
no normal regeneration command. A future intentional baseline migration
must be explicitly reviewed; never change the digest to hide regressions.

## Collision audit

Both strict and permissive (including pending aliases) indexes are audited
per question. The audit checks exact normalized keys, competing suffix
paths, and a diagnostic Latin-only folding key. The latter conservatively
flags cases involving doubled letters, alternate long vowel spelling,
zh/l, th/t, dh/d, ph/f and w/v. It does not infer an alias's language, does
not transliterate another script, and is not a comprehensive transliterator.

The actual matcher is exercised against all normalized direct/one-suffix
witnesses derived from the legacy answer inventory. These are generated
regression probes in two modes (some are repeated between modes), **not**
independent accuracy or player-survey measurements. Fuzzy spelling remains
advisory exactly as before.

| Check | Observed |
|---|---:|
| Culture questions | 40 |
| Direct/exact/suffix witness checks (two modes) | 9,033 |
| Existing within-question exact collisions, either mode | 0 |
| Existing within-question suffix target conflicts, either mode | 0 |
| Existing within-question diagnostic Latin-fold conflicts, either mode | 0 |
| Cross-question canonical exact overlap groups (Phase 8.2) | 172 |
| Cross-question exact overlap groups including aliases | 308 |
| Cross-question lossy fold overlap groups with distinct exact keys | 21 |

The 308 groups include the canonical overlaps; fold groups can overlap
with exact groups. These are candidate clusters of strings belonging to
different entity IDs across question scopes, not confirmed duplicates or
an estimate of answer errors. Different meanings can share a name.
For example, the distinct provisional IDs around
Thirupparankundram/Thiruparankundram Murugan Temple need editorial
disambiguation before reuse. No automatic identity merge or alias
promotion is permitted.

## Membership preview guard

Phase 8.3's proposal/review CLI now requires the frozen integrity gate
when it loads the inherited pilot. URL-shaped evidence locators must
use HTTPS on the registered source host (www-equivalent, no credentials
or alternate port); non-URL page/record locators remain valid text.
This does **not** establish that the cited URL exists, supports the
claim, or grants permission to reuse its contents.

For each touched question, both strict and permissive preview indexes
must introduce no exact, suffix-shadow, or diagnostic fold conflicts.
Existing accepted direct witnesses must keep their original answer IDs;
the original frozen benchmark additionally protects observed stages,
suggestions and labelled negative controls. A new fold collision is
quarantined for a later explicit disambiguation review, even if it might
be a legitimate distinct entity. There is no unsafe bypass or
automatic acceptance of a unique fold. Folded keys are never passed to
the live matcher. Proposed, rejected and excluded rows do not enter
the candidate catalog. No real memberships have been added here.

## Provenance audit and review queues

The audit validates local row-level source IDs against the target
question, source registry metadata, alias ID/script, and item evidence
locators against the original candidate review ledgers (including
correction provenance where applicable). Unknown licence fields remain
unknown rather than guessed from publisher or domain.

| Evidence inventory | Count |
|---|---:|
| Memberships with item-record evidence | 1,236 |
| Memberships with only broad answer references | 809 |
| Alias assertions with item-record evidence | 1,459 |
| Alias assertions with only broad answer references | 438 |
| Pending native-speaker alias assertions | 13 |
| Alias assertions without recorded language | 1,897 |
| Sources with licence metadata requiring review | 85 |

Item-record evidence means the local record has a traceable locator,
not that a person independently checked the factual claim or commercial
licence. The unknown-language queue overlaps other queues and requires
linguistic review; script detection alone cannot establish language.

## Run the checks

```powershell
python -m tools.culture_integrity check
python -m tools.culture_memberships check
python -m tools.culture_benchmark check
python -m unittest discover -s tests -p test_culture_integrity.py -v
```

To write the complete machine-readable audit (including individual
question/answer/entity IDs, spelling overlap groups, source references,
and pending review queues):

```powershell
python -m tools.culture_integrity check --report phase84-audit
```

The report is created in `build/culture-integrity/phase84-audit.json`;
a repeated name is refused, so choose a new name on a subsequent run.
It does not include player data or change the live catalog. JSON output
is easy to search using an editor or script. CI performs the check on
all existing platforms.

## Remaining work and go/no-go

The gate proves structure, provenance consistency, and direct-match
collision safety for the current pilot, not comprehensive real-world
validity, native-speaker coverage, or rarity accuracy. Factual source
verification, licence review, explicit resolution of ambiguous
cross-question overlaps and held-out gameplay coverage testing remain
necessary. Phase 8.5 should compare independent cases and the actual
candidate projection, document every changed result, and make the
activation decision explicit. Do not activate the new architecture
just because structural CI passed.
