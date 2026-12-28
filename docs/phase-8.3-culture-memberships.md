# Phase 8.3 — Culture membership review and offline preview

Baseline: main commit `520db0cb7543b3ef2a32be29828f505a7fb7b431`.

This phase enables the **editing workflow** for reusable entities, not a
production migration. No changes to existing game answers, questions,
scoring, rarity priors, daily archives, API or frontend. All 2,045 inherited
Culture memberships and 1,897 alias assertions remain frozen. There are no
real new proposals or decisions at delivery; tests use temporary synthetic
decisions, not factual evidence. Phase 8.2's four tables remain unchanged.

## Review ledger

Two additional CSVs in `data/entity-pilot/culture/` record staged work:

- `membership-proposals.csv`: a stable proposal ID derived from the question
  and existing entity; original question version and fingerprint; preferred
  entity label; registered target-question source ID; specific evidence
  locator and scope reasoning; proposer and date.
- `membership-decisions.csv`: proposal ID plus SHA-256 of the exact proposal;
  action, reviewer, date and review justification. An edit after review,
  including a changed locator, invalidates the decision. Git is the
  editorial revision history; the digest is an integrity guard, not a
  signature, authentication or proof of factual validity.

A source ID in the registry is not proof of eligibility. A reviewer must
read the exact evidence and establish that the entity satisfies the actual
question's scope. The operator is responsible for the correctness of the
review, attribution, and liability/licence checks. The tool records the
reviewer's asserted identity; it does not authenticate them or claim
independent review. Unknown source licence metadata is not upgraded.

The workflow:

```text
existing entity + target question + evidence
                 |
              proposed
          /      |       \
     rejected  verified  excluded
                  |
               excluded
```

Only a currently verified membership can enter **the preview**. Rejected
and excluded pairs are terminal; exclusion can also remove a previously
verified staged addition. An excluded pair cannot quietly be proposed
again. Existing legacy answers cannot be excluded, edited, or removed by
this workflow. Such changes need a separately reviewed versioned migration.
No automatic attribute filter, fuzzy merge, source import or alias promotion
creates a verified membership.

## Operator commands

Run from the repository root. The first two commands discover identifiers
and source metadata; neither creates anything:

```powershell
python -m tools.culture_memberships questions
python -m tools.culture_memberships find "Meenakshi"
python -m tools.culture_memberships list
python -m tools.culture_memberships check
```

Search returns matching entities and their existing memberships, not
recommended additions. Alias-based search is discovery only; an alias
does not automatically become approved in the target question.

After personally checking the exact evidence for an eligible entity,
replace every placeholder in this command (do not submit the literal
placeholder text or invent evidence):

```powershell
python -m tools.culture_memberships propose --question-id "<question-id>" --entity-id "<entity-id>" --source-id "<registered-source-id>" --locator "<exact record URL or page/record reference>" --reason "<why this entity meets the question rules>" --proposed-by "<your reviewer handle>"
```

The command returns the proposal ID and `proposed` status. Inspect the
evidence, then explicitly record one of these decisions:

```powershell
python -m tools.culture_memberships review "<proposal-id>" verified --reviewer "<reviewer handle>" --reason "<how evidence establishes eligibility>"
python -m tools.culture_memberships review "<proposal-id>" rejected --reviewer "<reviewer handle>" --reason "<why it fails the scope>"
python -m tools.culture_memberships review "<proposal-id>" excluded --reviewer "<reviewer handle>" --reason "<why the pair must remain unavailable>"
```

These are alternatives, not commands to run sequentially. A previously
verified staged pair can later be explicitly excluded. The default date
is the operator's local date; use `--date YYYY-MM-DD` for a known review
date. The CLI serializes local edits with an exclusive lock and validates
the resulting ledger/preview before atomically replacing a CSV. If a
crash leaves `.membership-edit.lock`, first check no editor is running,
then remove only that stale lock. Concurrent manual file edits are not
supported. Never put private player logs or personal information in the
Git-tracked evidence/review fields.

## Preview and safety checks

```powershell
python -m tools.culture_memberships preview --name culture-review-01
```

This writes two files in a **new ignored** folder
`build/culture-previews/culture-review-01/`:

- `candidate-catalog.json`: game-compatible catalog shape for offline
  comparison; includes baseline answers and the currently verified additions.
- `review-report.json`: proposed/verified/rejected/excluded counts, reviewed
  ledger, stable staged answer IDs, baseline/candidate versions and fingerprints,
  and every frozen benchmark difference.

A second export with the same name is refused. Never point the live API
at this candidate; scoring priors and daily challenge publication have
not been migrated. Neither file replaces `build/catalog.json`.

The preview uses a deterministic per-question/entity answer ID for new
memberships. It increments the affected question's version **once** and
updates its expected answer count. Other questions and all original
answer IDs/records remain identical. It does not copy aliases from another
question, including pending ones. Source metadata remains unchanged. It
checks name/alias collisions (including pending alias keys), registered
source membership, fingerprints, matching of the staged canonical and
strict frozen regression controls. It rejects changes to previously
accepted frozen inputs and new accepts of labelled negative controls.
Other changed results are reported, not hidden or automatically approved.

Version increments are prospective: multiple preview builds can use the
same next version with different fingerprints. They are not published
versions, do not create rounds or votes, and do not rewrite historical
archive scores.

## Validation and remaining work

```powershell
python -m tools.culture_entities check
python -m tools.culture_benchmark check
python -m tools.culture_memberships check
python -m unittest discover -s tests -p test_culture_memberships.py -v
```

CI runs the existing frozen controls and the new ledger/preview check.
Tests cover review state transitions, exclusion, stale and tampered
proposals, source validation, duplicate and homonym/alias collisions,
frozen negative controls, delta reporting, stable scope, output isolation,
and mutation refusal on invalid CLI review. Synthetic test evidence is
not a real endorsement of any membership.

The current checks prevent known regressions, but do not prove that every
new answer is factually correct or all possible unseen conflicts are
covered. Phase 8.4 must add wider data integrity, collision and provenance
audit gates. Phase 8.5 must independently validate coverage and explain
matcher differences before deciding on a production switch. No update to
the original golden baseline is permitted to hide differences.
