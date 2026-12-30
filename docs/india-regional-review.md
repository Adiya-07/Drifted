# Regional and Global Explore review

Explore has two server-filtered modes. Regional means India; Global means
general/world prompts. General science and animal/nature questions appear in
both, but explicitly Indian nature questions stay regional. From 30 December 2026 (IST), the automatic Daily Dive uses only broad general or international casual prompts, with the preceding seven-day cooldown where coverage permits. Earlier dates and existing published challenges retain their original schedules and scores. The home screen opens Explore directly; the selected pool persists across sessions and replay.
The explicit scope map lives at `data/question-pools.json`; keep its IDs in
sync with the catalog whenever importing or removing questions.

## Combined local playtest

The 175 candidate questions are not in live data. Build a separate catalog and
use separate private databases (the target directory must not already exist):

```bash
python -m tools.india_review --out build/india-review-v2
TEAKADAI_DATA=build/india-review-v2/data \
TEAKADAI_RARITY_DB=build/india-review-v2/build/rarity.sqlite3 \
TEAKADAI_REVIEWS_DB=build/india-review-v2/build/reviews.sqlite3 \
TEAKADAI_SESSIONS_DB=build/india-review-v2/build/sessions.sqlite3 \
python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open http://127.0.0.1:8000, menu → Explore → Regional. The shadow copy is
for local unranked testing: auto-collected aliases are candidates, not
human-reviewed data. Do not deploy the shadow data or repurpose its databases.

The combined review has 282 India-specific prompts across the seven target
themes (plus two India-specific nature prompts), 13 shared prompts, and 50
general-only prompts. Today's reserved questions are excluded in Explore.
The 175 new drafts include the source-backed patches from
[the recognition repair ledger](planning/india-recognition-repairs.json).
Two existing questions (mosques and South Indian singers) gain three answers
and new versions **only in the isolated copy**. The other 170 fingerprints
are unchanged in the shadow; all 172 live fingerprints are unchanged. Drafts
and both modified questions are excluded from ranked planning on eight probe seeds.

`review.json` (under the chosen output) contains editorial probes, recognition
results and unresolved cases. This is a 57-case diagnostic, not a statistically
representative or independent human test. Known alternate canonical renderings
are explicitly listed in the probe fixture. Direct acceptance and correct
suggestion are counted separately. A miss or different identity is a review
case, not automatically a missing membership.

## Recognition repair round (29 December 2026)

The original 57 probes are now regression tests, not accuracy estimates:
the 11 flagged cases consisted of ten repair records and one already accepted
payasam identity. They now produce 36 direct matches and one correct
suggestion among 37 positives; 20/20 negatives are not directly accepted.

A second 28-case editorial probe was authored separately from the repair list.
Its first run exposed six actual misses and one alternate canonical rendering
(Doddabetta / Doda Betta). After adding six evidence-backed repairs and
adjudicating that rendering, both probe sets have an empty review queue.
The second set is now also a regression set, **not independent validation**.
Combined: 58 positive probes recognized (direct or suggestion), 27 negatives
not directly accepted. The sources are factual identity/credit references;
no article text, film media or songs were copied. Licence and native-speaker
review still need to happen before production.

The combined API test selects seven prompts in each of the seven regional
themes and submits one canonical name per prompt (49 checks). It asserts
accepted identities, scope separation, no ranked flags, no daily rounds or
rarity votes, and unchanged live fingerprints. This is synthetic gameplay,
not a human beta or proof of comprehensive coverage.

Next: invite players to explore these themes using their own answers, review
unresolved reports, and rerun the next unseen test set. Keep the existing
production daily catalog and archived receipts unchanged.
