# Regional and Global Explore review

Explore has two server-filtered modes. Regional means India; Global means
general/world prompts. General science and animal/nature questions appear in
both, but explicitly Indian nature questions stay regional. The daily and
archive policies are unchanged. Home practice retains its original selection.
The explicit scope map lives at `data/question-pools.json`; keep its IDs in
sync with the catalog whenever importing or removing questions.

## Combined local playtest

The 175 candidate questions are not in live data. Build a separate catalog and
use separate private databases (the target directory must not already exist):

```bash
python -m tools.india_review --out build/india-review
TEAKADAI_DATA=build/india-review/data \
TEAKADAI_RARITY_DB=build/india-review/build/rarity.sqlite3 \
TEAKADAI_REVIEWS_DB=build/india-review/build/reviews.sqlite3 \
TEAKADAI_SESSIONS_DB=build/india-review/build/sessions.sqlite3 \
python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open http://127.0.0.1:8000, menu → Explore → Regional. The shadow copy is
for local unranked testing: auto-collected aliases are candidates, not
human-reviewed data. Do not deploy the shadow data or repurpose its databases.

The combined review has 282 India-specific prompts across the seven target
themes (plus two India-specific nature prompts), 13 shared prompts, and 50
general-only prompts. Today's reserved questions are excluded in Explore.
The 175 new drafts provide 8,616 memberships and 31,520 alias candidates.
All 172 existing fingerprints remain unchanged; draft questions were excluded
from ranked planning on eight probe seeds.

`review.json` (under the chosen output) contains editorial probes, recognition
results and unresolved cases. This is a 57-case diagnostic, not a statistically
representative or independent human test. Known alternate canonical renderings
are explicitly listed in the probe fixture. Direct acceptance and correct
suggestion are counted separately. A miss or different identity is a review
case, not automatically a missing membership.

Current diagnostic: 25 direct matches and one correct suggestion out of 37
positive inputs; 20/20 negatives were not directly accepted. Eleven positive
cases require review. No production activation, verified rarity calibration,
licence clearance or human validation is claimed.
