# Explore playtest

From the repository root in a Python 3.12 virtual environment, run

```bash
python -m pip install -r requirements.txt
python -m tools.explore_beta
```

Open http://127.0.0.1:8000 and choose Explore. The first build takes several minutes.
Later runs reuse build/beta. To rebuild after updates, use a new path such as
`python -m tools.explore_beta --out build/beta-v2`. The launcher checks the
three bulk source manifests on restart. It does not detect other edits to
a cached catalog. The beta uses the base catalog for Daily and Archive, separate SQLite files and the same browser
storage keys as regular local play, so use a separate browser profile for
testing to preserve the original guest session.

## What's included

The build combines the 172-question base, 175 Regional drafts, 36 Global
Geography drafts, 40 World Culture drafts and 28 bulk prompts. There are
451 questions and 271,880 question-answer memberships in this snapshot.
An answer can belong to several questions. Two Regional repairs change
the isolated catalog only. See [regional sources](india-regional-review.md).
Counts before Daily reservations and the genre overlap filter follow.

| Theme | Regional | Global |
| --- | ---: | ---: |
| Food | 41 | 15 |
| Geography | 41 | 40 |
| Cinema | 40 | 11 |
| Music | 40 | 10 |
| Culture | 40 | 40 |
| Sports | 40 | 14 |
| Everyday life | 40 | 24 |
| Nature | 13 | 11 |
| Science | 2 | 2 |

A single prompt can be available in both regions. The expanded music genre
prompt replaces the shared version in Global Explore when available.
The World Culture category appears under its own name in Global.
Other pilots requiring external inputs remain separate. No staged pack is
approved for public release. Raw entry counts cannot establish recall.

## Two players

Check Two players before picking a theme or Random dive. Player 1 plays
first while Player 2 looks away. The next diver starts their own timer
after the handoff. Both play the same prompt order. The second result shows
the combined scoreboard, with individual details for Player 2. Higher
points win and identical scores draw. Refresh abandons the local match.
There is no online room, identity check or anti-cheat guarantee.

## Data and calibration

The importer also accepts standalone `--cinema-pack`, `--sports-pack`
and `--music-pack` flags with a fresh `--out` directory. The bundled
Wikidata snapshots contain [CC0 structured facts](https://www.wikidata.org/wiki/Wikidata:Copyright).
The music collector uses direct human occupations or explicit group or
genre classifications. The main samples require five or more sitelinks
and stop after 8,000 rows per query. A separate query retrieves selected
familiar names. Sitelinks filter the import. A separate frozen snapshot informs Explore scoring. English and language-neutral
labels can repeat. Conflicting spellings for an item in a scope within
a snapshot are held, and cross-snapshot conflicts fail the build.
The ledger includes the editorial variants. See bulk-report.json and
bulk-evidence.jsonl in the generated directory.

For a voluntary first-answer study use a separate session for each person.

```bash
python -m tools.culture_playtest collect --pack music
python -m tools.culture_playtest summarize --pack music
```

Substitute sports or cinema as needed. For a custom build append
`--data build/beta-v2/data`. Keep local-playtests private. A participant
should take the study only once per pack. Each run creates a new anonymous
ID. Review skipped and unresolved responses before interpreting the
accepted-only estimates. No measured tiers below 100 accepted observations
per prompt. The study writes no game votes.

## Phase 10 rarity

The beta includes a frozen `explore-familiarity-v1` snapshot. Run the following
against a complete build to verify every membership has a tier and the
matcher can reach all five rewards on each expanded prompt.

```bash
python -m tools.explore_familiarity audit --beta build/beta
```

The combined catalog has 170 unchanged prompts and 281 new or revised
prompts. The latter contain 260,046 memberships. Of these, 250,032 have
Wikidata sitelink counts and 5,598 have GeoNames population values.
The remaining 4,416 have no numeric signal. Existing editorial tiers
carry forward by ID on the two repaired questions. Other missing values
and flat or very small samples default to Uncommon. The 413 named
editorial adjustments in `engine/explore_signals/editorial.json` take
precedence. These are design judgments for playtesting. Local recall,
particularly for regional songs, may differ substantially.

Each signal vector follows the catalog's sorted answer IDs and is bound
to the prompt, ID, version, ordered IDs and names by SHA-256. A changed
question falls back to starter scoring until rebuilt. Aliases score
through their canonical ID. Equal values share their midrank. Descending
percentile bands start at 0, 5, 20, 50 and 85 percent for Obvious through
Trench. These bands describe catalog entries, never player probabilities.
No network lookup occurs during play.

### Optional private study

Collect one session per consenting participant. Use a clean directory
for each study. Review missing answers and skips in the summary first.

```bash
python -m tools.culture_playtest collect --pack explore --limit 7
python -m tools.culture_playtest summarize --pack explore
python -m tools.explore_beta --study local-playtests/explore
```

The launcher rematches raw responses on startup. Only aggregate counts
for matching question fingerprints with at least 100 accepted answers
are used. Each participant ID counts once per question. A fresh session
gets a fresh ID, so organisers must prevent repeat participation. The
beta uses these samples only when the game has zero observations for
that question. The existing Wilson tier gets zero weight at 100,
50 percent at 400, and full weight at 700. Playtest receipts are labelled.
Restart without `--study` to remove the overlay. Daily, Archive and the
persistent game vote store never receive these responses.

### Refreshing the snapshot

Wikidata structured data is [CC0](https://www.wikidata.org/wiki/Wikidata:Licensing).
The 30 December 2026 collection uses the total sitelinks property,
including projects beyond Wikipedia, taking the maximum for multiple
QIDs supporting one membership. Counts change over time. The committed
vectors preserve the exact inputs to ranking. For population, Drifted
extracts the population field from [GeoNames](https://www.geonames.org/)
cities15000.zip and countryInfo.txt under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Place both files in build/global-geo-raw. Expected file digests and
source URLs are in [the geography manifest](planning/global-geography/manifest.json).

```bash
python -m tools.explore_familiarity fetch --sitelinks build/new-links
python -m tools.explore_familiarity build --sitelinks build/new-links --out build/new-signals
```

Use a fresh directory to refresh live counts. Interrupted requests can
resume with the same command. Review changed values, update the three
signals files in engine/explore_signals, then run the audit and tests.
When changing a published scoring snapshot, version the policy and keep
old receipts readable. Data rights review of the underlying beta answers
remains separate.

## Deployment rehearsal

The Dockerfile packages the base catalog only. Run one instance with
persistent SQLite storage. Test with a private loopback binding first.

```bash
docker build -t drifted .
docker run --rm -p 127.0.0.1:8000:8000 -v drifted-state:/app/build drifted
```

Check /health, start a dive, restart with the same volume and verify
recovery. Before public traffic, verify data and asset rights, provision
HTTPS, configure edge rate limits for actual client addresses, rehearse
backup and restore of the volume, and test concurrent sessions. The app
ignores forwarding headers and a shared proxy may hit the peer limit.
