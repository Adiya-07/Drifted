# Global Sports preview

Build the bundled snapshot from the repository root with the project's Python
dependencies installed. No Wikidata connection is needed. Use a fresh output
directory for each build. The example below uses bash.

```bash
mkdir -p build
python -m tools.bulk_import --sports-pack --out build/sports-review
TEAKADAI_DATA=build/sports-review/data \
TEAKADAI_RARITY_DB=build/sports-review/build/rarity.sqlite3 \
TEAKADAI_REVIEWS_DB=build/sports-review/build/reviews.sqlite3 \
TEAKADAI_SESSIONS_DB=build/sports-review/build/sessions.sqlite3 \
python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

The preview adds 12 sports prompts to a copy of the base catalog. All are
Global and review-only. The existing 172 questions retain their fingerprints.
The practice API checks used the isolated databases. The preview has no
calibrated player rarity. No production catalog or database is overwritten.

| Prompt | Distinct spellings before aliases |
|---|---:|
| Player in any of the five covered sports | 34,850 |
| Soccer club or club team | 9,517 |
| Soccer player | 8,632 |
| Cricketer | 7,085 |
| Tennis player | 6,644 |
| Basketball player | 6,492 |
| Baseball player | 6,344 |
| Sports league | 6,005 |
| Recurring sporting event | 5,870 |
| Basketball team | 4,839 |
| Soccer league | 1,506 |
| Cricket team | 1,141 |

The 98,925 entries count each question separately. A player may count for
multiple sports. Names with the same normalized spelling share one answer
within a question. Evidence retains each contributing item ID. The import
also accepts 54 question-specific aliases. It holds 196 conflicting label
groups for review. See each source's held_labels in the generated
bulk-report.json and the per-answer bulk-evidence.jsonl.

## Evidence and limits

The [13 compressed CSV files](sports-snapshots/) contain
[Wikidata structured facts under CC0](https://www.wikidata.org/wiki/Wikidata:Copyright).
The [pilot manifest](bulk-sports-pilot.json) records queries, SHA-256 digests
of uncompressed CSV bytes, question totals, and matcher and local API probes.
The bundled runner verifies each digest before compiling. A digest confirms
snapshot identity only. Source classifications and labels may contain errors.

The collector uses direct human and occupation claims for players and
explicit instance claims for teams, leagues and events. Selected recurring
events, leagues and club teams use specific item/type pairs. Only the exact
pair qualifies. The English and language-neutral labels are compared by item.
Conflicts are held unless an editorial display name matches a source label.
Short forms such as CSK and IPL are item-specific editorial choices. Alias
collisions are filtered by the shared compiler.

Bounded queries can omit popular answers and overrepresent some countries.
The initial 48 familiar-name checks missed Kylian Mbappé. An additional
claim-checked football query covered that case, and the final 48 passed.
These checks inform curation. Independent player coverage remains unmeasured.
The practice API accepted Real Madrid, Wimbledon, CSK, NBA and Virat Kohli
and rejected Lionel Messi for tennis and CSK for a basketball player.

## Refresh one source

```bash
mkdir -p build/fresh-sports
python -m tools.bulk_sports --recipe tennis --out build/fresh-sports
python -m tools.bulk_import --wikidata-sports build/fresh-sports/tennis.csv --out build/tennis-review
python -m unittest discover -s tests -p 'test_bulk*.py'
```

The raw CSV option accepts multiple paths. Review updated facts, held names,
counts and sample outcomes before replacing any bundled snapshot or pin.
The live endpoint may return a different subset or time out.
