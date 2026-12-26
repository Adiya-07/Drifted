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

## Trench's golden canyon illumination

The earlier enlarged-manta/miniature-echo animation was removed after playtest
feedback. After a Trench answer arrives at its earned depth, a golden light
spreads outward along both rock walls. Existing mineral bands, cliff facets
and the canyon rim glow, and two soft current fronts travel through the water.
The scene returns to its original ocean palette within 3.2 seconds. The
single manta remains its normal size and position, with a brief warm halo.
During a Trench descent, a temporary procession of ten spectral mantas
(eight on narrow screens) drifts in from all sides with a restrained dimming
of the water. These are large original silhouettes, not clones of the amber
mascot; the central answer remains clear. The gathering follows actual
descent progress and holds at the earned depth. As the golden light spreads,
each silhouette dissolves where the light reaches it, disappearing completely
within the first 1.15 seconds of the illumination and never reappearing as the
gold fades. No extra waiting period, shockwave rings or confetti are added. The score, depth, audio and Next prompt appear immediately on
arrival. Continuing cancels the effect, and reduced-motion mode bypasses it.
Rare and all other tiers retain their visual effects.

## Playtest fixes

- The prompt-launch, invalid-answer and correction cues use short, synthesized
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


## Final dive polish

Reward-specific travel timings, shared by the camera, sinking answer and
existing descent cue:

| Rarity | Descent |
| --- | ---: |
| Obvious (and starter points) | 1.8 s |
| Familiar | 2.25 s |
| Uncommon | 2.8 s |
| Rare | 3.75 s |
| Trench | 4.65 s |

Skip and timeout do not invent depth or force an animation. Reduced motion
still lands immediately. The reward and Continue button become available
when the earned depth is reached, not when the afterglow finishes. A resumed
daily reveal starts at the depth before the last receipt so only that earned
distance is replayed. Answer deadlines, archive isolation and scoring are
unchanged. The existing audio asset and reward cues are unchanged; only the
descent cue's playback rate is matched to its new travel duration.

The protagonist now banks and relaxes continuously with descent progress.
Depth-linked haze and subtle edge shadows deepen the canyon without adding
ambient wildlife below the upper kilometre; Rare pressure and the Trench
gathering/golden canyon retain their independent effects.

The result screen leads with earned depth, zone, score, correct-answer count,
highest displayed tier and a breakdown. Its share preview contains only scores,
rarity marks, tier counts and the existing provisional/archive/practice labels,
never the prompts or canonical answers. Native sharing is offered when
supported; Copy remains available. Private per-answer details, the discovery
journal, the depth chart and navigation remain accessible.

Narrow screens have safe-area padding, larger secondary touch targets, a
compact results chart and a keyboard-aware input layout. Browser viewport
changes have no impact on the countdown. The five-tier controller sequence,
restored reveal, native-share mock, keyboard viewport mock, and canvas motion
checks cover these changes. A real phone and audible playback remain manual
playtest items.
