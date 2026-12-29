# Global Geography review — 29 December 2026

**40/40 candidate prompts** (4 existing, 36 new). This is an isolated local
playtest bank, not a production import or a coverage certification.

## Acquisition and integrity

- GeoNames official [export](https://download.geonames.org/export/dump/) (CC
  BY 4.0; attribute GeoNames and disclose filtering): country information,
  first-level administrative names, and the cities15000 export.
- Natural Earth [1:10m name attributes](https://www.naturalearthdata.com/downloads/10m-physical-vectors/)
  ([public domain](https://www.naturalearthdata.com/about/terms-of-use/)):
  river, lake, geographic region, elevation and marine feature classes. Large
  Wikidata SPARQL requests timed out; small record lookups worked. No global
  entity dump was fetched. Neither source is an exhaustive world gazetteer.
- Individual Wikidata (CC0) facts and separately checked official references
  repair missing names. Other reference pages are evidence for factual names
  only; no text passages or media were copied. Their reuse clearance remains
  pending. GeoNames and Natural Earth source hashes, candidate file hashes,
  original row identifiers, canonical names and alternate labels are retained
  under `global-geography/`. Large subsets are split for review.
- 10,035 source rows; 9,411 new question-answer memberships, 3,028 candidate
  aliases. Duplicate segments/names consolidated, two invalid names and 50
  colliding aliases quarantined. Identically spelled cities count as one answer
  spelling without asserting that geographically distinct locations are the
  same entity. Source aliases are enabled only inside the shadow catalog.
- Natural Earth is a map label dataset; mixed classes require careful editorial
  filtering. For example, the Iberian Peninsula is labelled as a plateau in
  one layer; this was corrected. The country word prompts filter aliases by
  the actual letter rule. Country universe is the 193 UN members and two
  observers; Oceania excludes Timor-Leste. Source-defined neighbour, currency,
  city population and capital scopes are not comprehensive or guaranteed current.
- All 172 live question fingerprints and the reference daily schedule remain
  unchanged when the review-only additions are staged. Review-only prompts
  cannot be automatically selected or explicitly published as ranked dives.

## Diagnostics

The first hand-authored probe accepted 139/146 positives (95.2%) and rejected
72/72 negatives. A separate second probe had 63/71 valid positives (88.7%;
one incorrect editorial label, Eritrea for countries ending in “ia”, was
removed). Missing items were repaired using name equivalence and explicit
references; the corrected two probe files contain 218 positives and 72
negatives, all passing as regression cases. These are small editorial samples,
not independent human-labelled or representative gameplay results. The
five missing-category and alternative-name repairs are recorded in the
collector; do not use repaired cases to claim held-out accuracy. All indexed
canonical names and enabled aliases are tested against actual answer identity.

## Play locally

From the repository root, where the named output folder does not yet exist:

```bash
python -m tools.global_geo_preview --out build/global-geography-review
TEAKADAI_DATA=build/global-geography-review/data \
TEAKADAI_RARITY_DB=build/global-geography-review/build/rarity.sqlite3 \
TEAKADAI_REVIEWS_DB=build/global-geography-review/build/reviews.sqlite3 \
TEAKADAI_SESSIONS_DB=build/global-geography-review/build/sessions.sqlite3 \
python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open Explore → Global → Geography. Today’s reserved prompts may reduce the
available count below 40. To include the previous Regional candidate bank,
first run `python -m tools.india_review --out build/india-review`, then use
`python -m tools.global_geo_preview --base build/india-review/data --out build/combined-review`
and substitute that latter directory for all four environment paths.

The collector can be rerun (network access needed for uncached sources):
`python -m tools.global_geo_collect --cache build/global-geo-raw --out build/global-geo-new-source`.
Do not overwrite the reviewed source pack without inspecting the differences.

## Release decision

**NO_GO for activation.** Every question needs independent coverage samples
(at least 20 positive inputs and 10 negatives), review of source membership
and alias precision, per-question recognition gates, additional licence
review for supplementary references, and human/player-based rarity
calibration. Drafts use starter scoring in unranked Explore, not fabricated
rarity observations. Keep production and archive data untouched.
