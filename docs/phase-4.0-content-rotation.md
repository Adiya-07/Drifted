# Phase 4.0 — Question bank expansion and intelligent rotation

## Scope

This content-only milestone builds on Phase 3.9 (PR #19). The ocean rendering,
journal, emblems, and game controls are unchanged. The daily and practice APIs
retain their existing contract and the daily timer remains 25 seconds.

| Metric | Phase 3.9 | Phase 4.0 |
| --- | ---: | ---: |
| All prompts | 55 | 94 |
| Ordinary rotation prompts | 21 | 60 |
| Canonical answers | 3,197 | 4,867 |
| Alias entries | 2,625 | 3,000 |

The new prompts span 24 everyday categories (food, lifestyle, nature), five
geography prompts, five entertainment prompts, and five Indian food/culture
prompts. New lists have 23–144 canonical candidates each. Closed geography
lists rely on UN regional definitions, existing district snapshots, and state
capital references. Language starter vocabulary uses the Census of India's C-16
mother-tongue directory. Other everyday categories use category-specific
reference directories and editorial candidate selection. Sources are registered
per question in the manifest, not evidence of independent verification of every
candidate. The open categories are starter vocabularies, not exhaustive lists.

The review pass corrected peanut chikki, plantain, shirts, mooru, Orrisa and
Kovai, plus selected high-confidence Tamil, Malayalam, Telugu and Kannada
script aliases. Local language review and missing-answer collection remain
necessary; the aliases are not a comprehensive translation of the catalog.
Existing prompts changed by corrections have version bumps and corresponding
estimate version updates; frozen historical challenges remain intact.

## Calendar

The deterministic reference calendar uses least-recently-used ordering and a
date-seeded tie breaker. The planner keeps four everyday, one geography,
one entertainment and one regional prompt, no more than two from the same
category, and avoids specialist prompts. The previous seven days are a cooldown
preference. Actual already-published challenges override reference history
when choosing a new daily. If the catalog or a group is too small to satisfy
the cooldown, use its least-recently-used candidates rather than violate the
round shape or invent content. Read-only preview, publication, and practice's
daily exclusion use the same planner. Published rounds are never rescheduled.

For a reproducible, database-free audit from the project root:

    python -m tools.audit_rotation --start 2026-12-25 --days 30
    python -m tools.audit_rotation --start 2026-12-25 --days 365

Both simulations on the Phase 4.0 catalog return all 60 available casual prompts,
zero consecutive-day repetitions, zero days with a seven-day cooldown
repeat, and a 700-point estimated ceiling in every round. These are deterministic
reference-calendar checks, not an absolute guarantee for a smaller catalog or
operator-curated history. An integration test forces a curated prior-day
conflict and then publishes 15 subsequent rounds; it verifies cooldown,
preview/publication consistency, and practice exclusion.

## Rarity and future work

All 60 ordinary prompts provide every estimated rarity tier including at
least two Trench candidates. Estimates remain subjective editorial balancing;
they are not actual answer probabilities or collected votes. More real
player-reported answers, native-speaker review, and frequency calibration are
required before expanding to 200 prompts or launching publicly. Practical
playtests should assess how readily players find one answer within 25 seconds,
how often a valid answer is rejected, whether the rare tiers feel believable,
and whether rounds remain varied week after week.
