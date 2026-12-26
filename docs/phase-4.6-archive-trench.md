# Phase 4.6 — Open-water trench and free archive

## Trench

The original shallow shoals and occasional faint ray silhouette remain above
1,000 m. The large repeated geometric vegetation, jellyfish, deep creatures
and vents have been removed from the ambient scene. The amber protagonist,
original tier emblems and journal specimen illustrations remain. The water
palette progresses from open teal to blue and deep violet. Continuous
world-depth rock edges and strata increase the width of each wall as the
player earns depth; relief varies locally, and the central channel never
closes. The ray stays inside the remaining water. The scale is visual, not a
geographically accurate representation of the Mariana Trench.

## Rare pressure descent

Rare (the bloom emblem) now triggers an irregular canyon-shaped pressure
shadow. Darkness and wall closure follow the actual descent progress and
hold at the destination until the reveal controller confirms arrival.
The answer remains luminous, then the shadow opens over 720 ms as the
arrival celebration begins. Other rarity tiers retain their existing
effects. Reduced-motion mode bypasses the pressure surge.

## Trench's golden manta burst

After a Trench answer arrives at its earned depth, the original amber manta
charges to up to 2.55 times its resting size. It releases a golden shockwave
and temporarily splits into ten luminous manta echoes (eight on narrow
screens). They fan out, curve back to the player ray and reform at its
original size and resting position in 2.8 seconds. The rock channel constrains
their positions and the expansion on narrow screens. The score, depth,
reveal text, existing reward audio and Next prompt button appear immediately
on arrival; the burst does not force players to wait. Only the Trench tier
uses this signature animation, which is cancelled on leaving the reveal and
bypassed in reduced-motion mode.

## Playtest fixes

- The prompt-launch and invalid-answer cues use short, synthesized
  non-vocal tones instead of the reported speech-like sprite segments.
  Timeout shares the same gentle rejection tone. Other effects, their
  timings and levels are unchanged; no original sprite file was modified.
- The airport question is version 2. Sitra Airport and Sitra International
  Airport are accepted playtester local-name aliases for Coimbatore
  International Airport, corroborated by its SITRA postal locality;
  Coimbatore Airport is also an explicit short-name alias. The three
  aliases share the same existing canonical ID and Familiar estimate.
  Published or reconstructed frozen challenges retain their original rules.

## Archive

- Archive is reachable from the surface and results. Choose a listed date,
  page earlier, or jump directly to a date.
- All closed dates from the existing 1 December 2026 dive-number origin are
  playable for free, with no replay limit or subscription. Previously
  published earlier dates remain eligible too.
- A published challenge is replayed with its recorded immutable slot
  snapshots and editorial rarity (including calibration policy when present).
- If a date was never published, archive start reconstructs its deterministic
  question rotation from the currently available catalog and published
  history, freezes the answer and rarity snapshots once, and saves a separate
  reconstruction. These are explicitly labelled; no original result is
  asserted and no backdated daily challenge is created.
- Legacy unranked rounds may receive practice-style starter points; historical
  daily results are not changed. Archive runs use the same 25-second local
  practice countdown, not official daily server windows.
- Archive uses separate API routes: GET /api/v1/archive,
  POST /api/v1/archive/start, /api/v1/archive/check and /api/v1/archive/report.
  Guest authentication, date and challenge validation, and normal request
  rate limits apply. The server rejects current/future dates in IST.
- No archive scorecard, rarity vote, daily round, daily pick or streak entry
  is stored. New cosmetic discoveries are browser-local and marked as
  archive. Reports use the frozen question's matching rules.
- A replay starts fresh when refreshed, just like practice. It does not
  resume a server-side session or save a competitive record.

## Verification

Automated archive tests cover immutable scoring, repeated play, date locking,
fresh reconstruction persistence, API authorization, correction suggestions,
reports, and isolation of all daily votes, scorecards, streaks and history.
Canvas tests verify monotonically narrowing canyon envelope, visible water
channel, no deep creature paths and compatibility with varied viewport sizes.
The normal browser-controller mock covers browsing, date selection, replay,
correction, timeout, share result and restart without daily write routes.
