# Phase 4.5 — Beta corrections and answer exploration

## Dataset changes

Four canonical question-answer entries and 23 aliases are new. Udumalpet is
valid in the India and South India town prompts; Kovai Kutralam Falls accepts
Siruvani Falls; Ramassery idli is a distinct style. Kushboo idli aliases the
existing Mallige idli (the regional naming overlaps), rather than creating
another vote bucket. Narthangai pickle maps to citron pickle. Mango accepts
additional regional-script common forms. Sources for the new entries are in
the manifest, and their editorial tiers are provisional, not measured. The
six affected question versions are incremented so past snapshots do not change.
Native-speaker review and significantly broader language coverage are still
needed.

## Answer exploration

Open Dive log and expand an expired dive. The authenticated
`GET /api/v1/history/explore?date=YYYY-MM-DD` endpoint returns at most one
alternative example per frozen tier (and an unranked example if applicable)
per question, excluding the player's own canonical answer. No aliases,
counts, other guests' answers, or full catalog are returned. The cutoff is
server-side midnight IST, not the player's local clock or completion time.
Examples are deterministic for a given daily snapshot. They may help with
later repeated prompts, which is part of the learning loop. The endpoint
cannot create votes, change points, or re-score a dive.

Sound is opt-in per page load. Six original generated UI cues are trimmed, level-matched and bundled as compact MP3s: submit plus the five rarity tiers. There is no continuous noise or ambience loop. Playback adds a gentle depth-dependent filter and never gates animation, timers, scoring or network actions. The audio was created specifically for Drifted, not extracted from another game.

The existing 12-specimen discovery journal already covers collection
milestones. Do not add a second collection system.

## Pilot checklist (for the operator)

Follow [Phase 4.3](phase-4.3-private-beta.md) for isolated database setup and
the private audit command. Recruit 12–20 consenting participants for 7–14
days; use separate browser profiles and avoid collecting names or contact
information. A localhost URL is not a remotely accessible beta deployment.

1. Ask each person to try daily mode without hints or answer lists.
2. Record only anonymous aggregate feedback: completion, correct out of seven,
   skip/timeouts, rejected legitimate answers, perceived rarity fairness,
   sound/reveal experience, and intent to return.
3. Use the built-in report link to submit questionable answers; review the
   reports with source evidence and native speakers.
4. Audit after the session; distinguish unresolved from resolved windows and
   practice reports from daily observations.
5. Prioritize prompts most players cannot answer and confirmed recognition
   gaps. Aim for most players reaching at least five correct of seven.
6. Do not adjust measured rarity or claim a representative distribution on
   the strength of this small pilot. The current calibration stays intact.
7. Test portrait mobile layout and sound on actual devices before broadening
   distribution; a public remote deployment requires its own review.

No real beta participants, measured rarity calibration results, or production
deployment are claimed by this change.
