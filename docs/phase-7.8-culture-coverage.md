# Phase 7.8 — Indian culture beta inventory and coverage

28 December 2026. This is a content milestone, **not a completed quality gate**.

- 40 culture questions (previously 22), 2,045 prompt-specific answer entries.
- Whole catalog: 172 questions, 12,014 canonical answers and 7,998 aliases.
- 18 new Explore-only prompts. Existing ordinary Daily Dive pool unchanged;
  frozen challenges retain their original catalog and scoring snapshots.
- Answers and aliases are question-scoped. Ambiguous exact aliases are not
  intentionally promoted. Rarity tiers are editorial estimates only.

## Content and provenance

The previously supplied ASI protected-monument list, registered GI list and
Census mother-tongue data remain the primary structured sources for the
phase 7.7 selections. This batch extends the relevant subsets into new
categories and adds editorial selections with reference locators in
`data/candidates/phase78-culture-review.csv`. Sources include ASI, IP India,
CCRT, IGNCA, Indian tourism authorities, educational references and the UNESCO
World Heritage list. The ledger records reviewed selections, not proof that
each row underwent independent item-level verification. No original bulk
documents or descriptive prose redistributed. The original source
documents have their own reuse terms; verify those terms before distribution.
Several local spellings are editorially reviewed; comprehensive native-speaker
validation remains outstanding.

New prompt groups: stepwells, historic mosques, historic churches, Jain sites,
gurdwaras, textile printing, metal crafts, wooden crafts, stone crafts,
theatre/storytelling, puppetry, dynasties, rulers, scripts, jewellery, Hindu
sacred texts, martial arts, UNESCO cultural sites. Some focused categories
are narrow and do not warrant all five provisional tiers.

## Diagnostics

The original probe set evaluates 727 intended positive input strings and
400 negative input strings. Some positives are spelling variants of the
same entity; a few are ambiguous or outside the exact question scope.
They are not a statistically representative recall estimate.

| Original probe run | Exact acceptance | Suggestions | Not found | Negative direct acceptance |
| --- | ---: | ---: | ---: | ---: |
| Before repairs | 602 | 25 | 100 | 0/400 |
| After initial repairs | 711 | 10 | 6 | 0/400 |

Three negative inputs still receive suggestions (no points unless the
player confirms a valid answer). Correct suggestion identity, scope and
disambiguation matter; suggestions are not automatic acceptance.

A second batch, authored after the expansion and evaluated before
additional corrections, uncovered further genuine missing answers. Of 120
input cases, 24 repeated normalized input strings from the first batch and
were excluded from this comparison. The remaining 65 intended positives
and 31 negatives included some scope-disputed items.

| Fresh diagnostic run | Direct acceptance | Suggestion | Not found | Negative direct acceptance |
| --- | ---: | ---: | ---: | ---: |
| Before second repairs | 20 | 13 | 32 | 0/31 |
| After second repairs | 47 | 12 | 6 | 0/31 |

The previous wrong suggestion for Kesgarh Sahib was fixed with a reviewed
alias. Remaining misses include disputed or out-of-scope cases: natural rock
shelters vs excavated caves, an ordinary stepped tank vs a stepwell,
a Sikh sacred text vs a Hindu one, Tirukkural (ethical literature; not
necessarily a Hindu devotional text), and two under-researched craft/weave
names. Keep these unresolved rather than blindly accept them. The follow-up
probe is now regression data too; it is not a truly independent held-out
benchmark. A different human/source reviewer should construct the next
set without access to the answer keys and adjudicate each expected identity.

### Separate ASI source-sample check — failed

A third small test selected candidate names from the ASI January 2024 source
inventory without looking them up in the expanded answer bank, excluding
normalized strings in the prior two probe files. It deliberately stresses
the lesser-known heritage tail rather than representative player recall.
The results were **1 direct match, 1 correction, 30 not found** on 32
candidate strings covering mosques, palaces and rock-cut caves. The choices,
page/item locators and input spellings are preserved in
`data/candidates/phase78-culture-asi-holdout.txt`. Some monument labels need
scope adjudication (e.g. gateways, individual caves or remains within a
complex); this is not a validated 32-answer human-held-out accuracy estimate.
Nevertheless many clear, eligible named sites were rejected. Do not inflate
coverage or certify these three prompts. Next: classify the outstanding
ASI records, map reasonable player spellings, verify identities, and test
a new independently selected sample. The answer bank was not adjusted after
this source check.

The 40-prompt API playthrough exercises scoring and checks that Explore
cannot write votes, daily rounds, or snapshots. It is synthetic functional
testing, not proof of enjoyable gameplay or mean player performance.

## Real-player blind recall study (local only)

Run from the repository directory, once per consenting player:

```powershell
python -m tools.culture_playtest collect
```

This shuffles all 40 prompts and records a first answer or skip without
revealing correctness. It stores a pseudonymous random session ID and
question fingerprint; it does not collect names or contact information.
Ask each participant to answer independently, once, without searches.
Local files are excluded by .gitignore. Do not commit or share raw responses.

```powershell
python -m tools.culture_playtest summarize
```

The report stores aggregates, skips, unresolved responses and canonical
counts per question. It rejects stale fingerprints and ignores duplicate
participant/question pairs. A new random session cannot detect the same person
participating twice, so the operator must enforce one study per person.
No game DB or live rarity estimates are modified. Review unresolved valid
responses first; accepted-only denominators can otherwise bias observed
frequency. At 100 accepted unique study responses per prompt the existing
Wilson policy can produce initial proposals; 700 is its full measured
weight threshold. Convenience-sample responses need not represent all Indian
players. No real player observations were available for this batch.

The next release gate remains the independent 20 distinct valid entities
(or complete finite set) and 10 negatives per prompt from phase 7.6,
plus real playtesting. Do not move on to Food & drink just because the
question count has reached 40.
