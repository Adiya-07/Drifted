# Global Explore: replay and answer-quality pass

## Replay

Solo Practice/Explore now remembers **offered** question IDs in the existing
private guest-session SQLite database. The selector shuffles ties but prefers
unseen questions, then the least recently offered. Mixed dives prefer different
themes among equally fresh candidates. History is shared between thematic,
random, Regional and Global requests, so a shared Science or Nature question
does not immediately reappear simply because a player switches pools.

Every request reserves its IDs inside one SQLite transaction. A refreshed
request or abandoned dive counts as offered, because a player may already have
seen the prompts; the history persists across server restarts and is deleted
when the guest session is revoked. A fresh guest token starts a fresh history.
No answers, timing data or popularity votes are stored by the scheduler.
Daily, Archive and the room-wide shared selection are unchanged. Today's
reserved daily prompts are still excluded. Derived challenges do not share a
dive with a parent or another challenge; they are optional when incompatible
with the desired dive length. Small/exhausted pools necessarily repeat.

## Quality

The original source-backed compressed packs are unchanged. A small
`data/global-content/quality-review.json` overlay applies only to Global Explore
content (including shared topics), supplies additional factual memberships and
explicit source IDs, removes non-sports from the ball-sport bank, and displays
more recognizable full names from WordNet aliases. Changed banks have version
2 so stale fingerprints cannot be used as new familiarity evidence. Additions
with unknown popularity retain starter/provisional scoring. The overlay
does not modify ranked sources or answer IDs in existing Daily/Archive.

The overlay contains 44 additional memberships, 10 removals, and seven
canonical-name adjustments across 14 questions. It retains the existing
membership IDs for name changes. Individual factual title and classification
records reference the Academy Awards, film institutes, publishers, Japan Game
Awards, World Athletics and the Artesia library; no media assets or source
descriptions are copied. WordNet additions use explicit noun synset identity
rather than relaxed matching. Do not regenerate a compressed pack and silently
ignore an outdated repair: missing repair targets and conflicting labels fail
validation.

### Validation results

| Set | Questions | Valid inputs | Direct or correct suggestion | Incorrect inputs | Incorrect inputs directly accepted |
|---|---:|---:|---:|---:|---:|
| First editorial diagnostic, before repair | 36 | 108 | 75 (69.44%) | 72 | 0 |
| Same cases, after repair (regression suite) | 36 | 108 | 105 (97.22%) | 72 | 0 |
| Fresh, different prompts after repair | 12 | 36 | 31 (86.11%) | 24 | 0 |

The case authors did not examine the answer banks before writing each set, but
the labels are editorial/AI-authored, not independently validated by people.
The first set is now **a regression suite**, not an independent post-repair
test. The fresh set is a small diagnostic, not a random sample. Recognition
includes a correctly identified advisory suggestion. Direct acceptance with
another canonical name is counted conservatively as identity review; negative
suggestions remain visible in the diagnostics and do not score automatically.

Fresh gaps include film origin, religious ceremonies, and specific numbered
fighting games. Three first-set cases still have a potentially overly broad
WordNet synonym identity (trumpet, tuba, frog). These require further source
review, not a threshold adjustment or automatically accepting all fuzzy hits.
Neither this pass nor the overall size of the catalog establishes 95% recognition
or 99% negative rejection for the entire game. Keep the beta designation.

Run:

    python -m tools.global_coverage --out build/global-regression.json
    python -m tools.global_coverage --fresh --out build/global-fresh.json
    python -m unittest discover -s tests -p test_global_coverage.py
    python -m unittest discover -s tests -p test_explore_rotation.py

## Next release gate

Collect additional independently labelled, previously unseen positive and
negative cases for every theme (including modern aliases, numbered titles,
and uncommon words). Keep repairing and freeze a new blind evaluation set
before reporting release-wide accuracy. Only then collect voluntary first-answer
responses from real players, with a minimum of 100 accepted unique-participant
observations **per question** for the existing initial measured rarity policy.
Do not treat this editorial diagnostic or source popularity proxies as player
frequency. No synthetic votes were created and no Global rarity calibration
was activated by this change.
