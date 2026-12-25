# Phase 4.4 — Personal dive log

Open **Dive log** at the surface or from a finished dive. The interface keeps
the timed question view unchanged. The log shows four lifetime stats:
deepest recorded depth, current/best daily streak, earned Trench answers
(split into measured and provisional rewards), and completed daily dives.
Each recent entry shows the IST date, correct/total prompts, recorded depth
on a fixed 0–10,000 m scale, and the color-coded outcome track. Load older
entries in batches of 14; no prompts, answer names or other players' data
are displayed. The Discovery Journal remains a separate browser-local
cosmetic collection, not a server score statistic.

## Data and score semantics

- The authenticated `GET /api/v1/history` endpoint accepts `limit` (1–30,
  default 14) and an optional exclusive `before=YYYY-MM-DD` cursor. Results
  are newest first, with `next_before` when an older page exists. Lifetime
  stats remain all-time regardless of the page cursor.
- The endpoint resolves the same anonymous guest session as the existing
  daily API. There is no player-ID parameter and no new history database.
  It derives records from the player's own persisted completed daily rounds
  and frozen scorecards; no rarity/answer recalculation, fake observations,
  or retroactive scores. Practice never counts. Repeated starts or identical
  retries do not add completed rounds.
- When opened, history can settle expired windows with the same server-side
  timeout finalizer used by scorecards and streaks. It cannot start a round,
  open the next question, extend a timer, award an answer or produce a vote.
  An active or unfinished round is not listed. Midnight uses the existing
  IST boundary. Completed all-skip rounds appear at zero scored depth (and
  do not qualify for a streak); historical wholly unranked rounds have no
  recorded score/depth, not a fabricated zero. Historical partly ranked
  rounds retain the recorded measured depth and a visible partial label.
- Any effective Trench reward, including estimated or blended, counts
  toward the earned Trench statistic. The two categories are shown
  separately to avoid presenting editorial estimates as measured rarity.
  Starter points are never Trench. Depth is the actual recorded daily
  score times ten, not a comparison normalized for curated round length.
  If several dives tie the personal depth record, the first date earned
  is displayed.
- The log is private/no-store and uses existing read-rate limits. No
  participant identifier, token, answer or snapshot ID, private report,
  future prompt or answer bank leaves the history endpoint. The guest
  token is stored by the browser, as before; losing or revoking it loses
  access to that guest history. No account recovery or device sync is
  introduced. Lifetime aggregation reads this guest's completed scorecards;
  response pagination limits the display, not the lifetime scan. Production
  indexing/cached summaries may be needed for very long histories.

## Verification

Synthetic temporary-store tests cover guest isolation, no-history state,
practice exclusion, retry safety, active rounds versus expired windows,
pagination, actual frozen rarity tiers, provisional versus measured Trench,
older unranked rounds, validation, and revocation. Controller tests cover
opening a fresh empty log without creating a session, paging authenticated
history, correct tier colors and returning to the existing result screen.
The personal history screen remains independent of game input and timers.

No changes to the dataset, standard seven-prompt South India-first mix,
25-second timer, rarity weighting, or ocean descent/reveal mechanics.

Phase 4.5 can introduce answer exploration after a completed dive, while
keeping daily question and answer banks hidden from active play. Actual
regional playtesting, native-speaker review, and empirical rarity calibration
remain necessary even with this history feature.
