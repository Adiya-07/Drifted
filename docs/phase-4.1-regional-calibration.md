# Phase 4.1 — South India-first game and honest rarity calibration

## Regional rotation

88 ordinary prompts (24 South Indian, 16 India-wide, 44 general, four international); 118 total including specialist questions. The standard seven-prompt dive chooses three South Indian, two India-wide and two general questions; on every fourth reference day, one India-wide question becomes international. No more than two questions share a category, and overlapping prompt families are mutually exclusive. A least-recently-used seeded planner tries the seven-day cooldown before relaxing it for small/custom catalogs or unusually constrained history. Existing published days remain frozen. Practice excludes the daily's prompts and uses the same mix with a random seed.

The 365-day reference calendar starting 2026-12-25 produced 1,095 South India, 639 India-wide, 730 general and 91 international slots; zero consecutive-day and seven-day repeat violations, all 88 ordinary prompts exercised and maximum estimated reward of 700 points every day. This is a deterministic calendar audit, not a live-player accuracy or difficulty benchmark.

24 new prompts cover cities, rivers, coastal destinations, temples, regional games, textiles, festivals, food, film performers, singers, composers and directors; India-wide topics include cities, cricket, heritage, breads, deities and national parks. Four older broad regional prompts return to normal rotation. Some prompts (textiles, national parks, directors) are intentionally more challenging than the everyday questions. Starter lists are editorial and reference-informed, **not comprehensively verified or exhaustive**; source links are category references and not evidence for every individual row. Real regional players should spot-check the new bank before a public launch, especially ambiguous shared names and regional/cultural variants. All reward estimates are provisional.

## Calibration

The frequency engine still calculates the Wilson upper bound and tier at >=100 accepted observations. New frozen daily slots and practice use a separate gameplay policy during the transition:

- 0–99: editorial estimate (starter if absent).
- 100–699: blend editorial points and measured points with weight (n−100)/600; choose the nearest reward tier, ties favor the higher tier.
- 700+: measured tier only.

This preserves Trench for an editorial Trench answer with zero observed selections through the transition. When observations indicate an answer is common, the reward converges toward common instead of abruptly dropping at 100. A real change in answer frequency can still change rewards; the policy does not guarantee that some answer will always attain Trench after calibration. A calibrating reward is explicitly labelled and separate from the true counts, Wilson rarity, and measured score. Frozen daily slots use the policy present at publication; raw frequency statistics and older rewards remain unchanged. The transition size is an initial design choice, not validated player research.

## Recognition and practice reports

Regression tests cover Ven pongal, Ragi dosa, Parakeet, T-shirts and முறுக்கு in their relevant prompts; existing answer variants remain question-scoped. Native alias coverage is still incomplete despite expansions in Tamil, Malayalam, Telugu and Kannada. Aliases enabled for gameplay are editorially checked; that does not mean a native speaker verified each one. Changing a question's accepted answer/alias list increments its version and changes its fingerprint, so new observations start a new exact-snapshot bucket; prior frozen rounds and votes remain stored.

Practice can report unresolved answers through the authenticated, report-rate-limited endpoint, excluding the current daily. The report enters the same private moderation queue as daily reports, without scores, votes, daily progress or streak effects. No automatic acceptance based on a report. The 25-second practice timer continues.

## Next

Private four-language playtest, reviewer-backed correction queue triage and calibration analysis. Then player-facing dive logs and post-completion-only answer exploration. Optional audio and private crew dives follow after core quality is validated.
