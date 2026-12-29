# World Culture review — 29 December 2026

**40/40 Global Culture candidate prompts** (all new). This is an isolated,
unranked Explore bank, not a production import or a claim of high coverage.
The 40 Regional Culture questions remain untouched.

The counts below describe the original Wikidata stage. The preview now also
includes the [complementary source pilot](culture-multisource-review.md) with
separate baseline and augmented diagnostics; it remains review-only.

## Source acquisition and audit

- [Wikidata structured data (CC0)](https://www.wikidata.org/wiki/Wikidata:Licensing),
  collected via its SPARQL and entity APIs. Query roots were checked against
  their English labels before collecting. Exact instance, subclass, occupation,
  award and ISO-language-code queries produced 6,716 primary source rows.
  Twenty-five additional focused queries (child classes, genre and script
  claims) contributed 2,433 distinct question/entity memberships. These are
  bounded samples selected by sitelinks for discoverability, not rarity.
- All primary/expansion queries, response SHA-256 digests, fetched QIDs,
  English labels, source alternate labels, descriptions, and the label-batch
  manifest are retained in `global-culture/`. Separately identified missing
  examples have 97 question-specific source-backed repair records, including
  the chosen QID, selected claims and original entity-response digest.
  The original source records remain distinct; equal normalized names may
  represent the same playable name without asserting real-world identity.
- Aliases are restricted to conservative similar English names and explicitly
  checked editorial spellings, with collisions quarantined. 581 unclear,
  generic or out-of-scope source records and 26 colliding alias entries were
  held back. Examples: Temple Mount is not itself a mosque building, cubism
  is not an architectural style, and a language is not automatically a
  language family. These rules are not comprehensive human curation.
- Result: 8,575 canonical question-answer memberships and 5,642 enabled
  preview alias candidates. The smallest question bank has 52 names; the
  largest has 352. Source aliases are review-only, not certified production
  aliases. Source titles/labels and factual claims only; no copied creative
  works or proprietary game content.

## Evidence and limitations

Before expansion, 49/80 (61.25%) of a second editorial sample were directly
recognized. Focused source expansion improved that to 58/80 (72.5%) without
adding those sample answers individually. The remaining 22 were repaired
using specific reviewed QIDs and alternate names. The 200 initial editorial
and 80 repaired sample cases now all pass as regression tests. All 120
general/plausible negative controls and six additional scope controls pass
(no direct false accepts); all 14,217 indexed names and enabled aliases
resolve to the intended game identity.

The third sample was frozen before the second repair pass and left untouched:
**22/40 (55%) direct recognition**. It is a small editorial sample, not
an independent human review or representative player trial. Some missing
examples are familiar (Garba, Rijksmuseum, Bengali script), and the
source's class structure and capped queries remain inadequate for coverage.
Those failures are retained in the generated diagnostic rather than quietly
converting them into successful test cases. The release decision is NO_GO;
do not represent the 280 repaired examples as independent accuracy.

The real API tests play seven prompts in each Regional/Global Culture mode.
No ranked Daily Dive or rarity observations are written. Existing question
fingerprints and the shared daily selection are preserved. Review-only
prompts cannot be published to ranked dailies. Rarity remains provisional
starter scoring in the unranked preview.

## Play

From the repository root with a fresh output directory:

```bash
python -m tools.global_culture_preview --out build/global-culture-review
TEAKADAI_DATA=build/global-culture-review/data \
TEAKADAI_RARITY_DB=build/global-culture-review/build/rarity.sqlite3 \
TEAKADAI_REVIEWS_DB=build/global-culture-review/build/reviews.sqlite3 \
TEAKADAI_SESSIONS_DB=build/global-culture-review/build/sessions.sqlite3 \
python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Choose Explore → Global → Culture. For both new Global themes, first run
`python -m tools.global_geo_preview --out build/global-geography-review`,
then `python -m tools.global_culture_preview --base build/global-geography-review/data --out build/global-combined-review`
and use the latter directory for the four environment paths. Use a separate
fresh output folder whenever rebuilding.

The generated `world-culture-review.json` records the holdout failures,
all membership/alias counts and baseline integrity. Collection can be
rerun with `python -m tools.global_culture_collect --cache build/world-culture-new-cache --out build/world-culture-new-source`.
Do not overwrite the reviewed pack or activate these candidates automatically.

## Next gate

Strengthen coverage using complementary factual datasets and explicit
class/alias review, then run independent human-labelled samples (20+
positive and 10+ negative inputs per question). Target 95% overall,
90% per prompt, 100% designated obvious and 99% negative rejection.
Review the remaining source memberships and calibrate rarity from real
players before production activation.
