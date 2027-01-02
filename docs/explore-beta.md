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
451 source questions and 271,880 source question-answer memberships in this snapshot.
Phase 11 adds 19 virtual challenges with 10,133 reused memberships at beta
startup, bringing the combined playable catalog to 470 prompts and 282,013
question-answer memberships before daily reservations.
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

## Phase 11 Explore quality

The isolated beta now offers an original mix of broad recall and constrained
challenges. For example, a player can name an African country with at least
four land neighbours, a one-word Tamil film, a dog breed with two or more
words, or a soccer team with United in its name. The new prompts select
existing source-backed catalog memberships using explicit spelling or country
roster conditions. Country intersections use unique common English names from
the two rosters. There is no identity merge of people or films by name.
No new source entities or rights are implied by derived memberships.

The 19 prompts have at least 20 entries each and five reachable reward tiers.
They inherit parent familiarity estimates, never parent response counts.
The extra spelling condition applies to the listed canonical name, with
reviewed aliases still able to identify the same entity. Aliases that also
identify an excluded answer are removed from the new prompt. Each challenge
has its own stable answer IDs, question fingerprint and study counts.
One challenge is reserved in themed or mixed Explore rounds when available.
Its parent questions are excluded from that round, and challenges whose
parents are reserved by the current daily are unavailable.

The presentation layer adds 60 alternate scenario prompts for the same
existing answer criteria. Daily and Archive use the original catalog.
In the isolated beta, 42 additional explicit Roman-letter spellings refer to
already accepted aliases. They are editorial spelling variants, not a new
native-language dictionary or independent native-speaker verification.
The code rejects alias collisions. Advisory consonant folding can recover
omitted vowels and several Indic spelling variants. Even a unique fold match
requires confirmation. Exact/alias acceptance is unchanged except for the
explicit curated additions. The base catalog remains unchanged.

The matcher caches up to eight question indexes per isolated beta process.
Length filtering and a safe similarity upper bound avoid unnecessary fuzzy
comparisons. No network requests, LLM calls or answer-bank downloads occur
during a submission. Dataset Lab uses the same beta matcher when attached.

### Verification and private beta

Build or start the beta as above. Run this quality audit against the complete
generated source catalog.

```bash
python -m tools.explore_quality --data build/beta/data
```

The 48-case regression set comprises 36 valid input controls (including
historic player reports and editorial variants) and 12 invalid controls.
Before the change, 15 valid inputs were directly accepted and 21 needed
confirmation. After the change, 34 were directly accepted and two needed
confirmation. All 12 invalid controls continued to receive no direct points.
All 19 derived questions have at least one independently matchable canonical
answer in each tier. These deliberately targeted controls demonstrate fixes,
not a representative player accuracy measurement.

For the next private beta, ask a small group of willing players to complete
one Regional and one Global seven-question dive. Have them submit missing
answers using the report button while playing. After the dives, record
whether the prompts felt understandable, whether a correct answer was missed,
whether a correction was appropriate, which rarity reveals felt satisfying,
and whether they would replay voluntarily. Collect answers with the optional
blind recall study above separately from gameplay. Study responses from
before the new alias inventory may have stale fingerprints and are ignored.
Review the report and aggregate counts locally, without publishing participant
inputs or inventing player rarity statistics.

Before wider release, run a fresh set of independent positive and negative
controls, aiming for at least 95% correct recognition and 99% rejection of
invalid inputs. Track direct acceptance separately from correct suggestions.
Also examine recognition per prompt and per language. Review the source
licences and test actual browsers and devices. Real participant responses
are still required to calibrate estimated rarity and validate engagement.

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

## Dive Together on a trusted local network

Run one server on the host laptop. On Linux, use the Wi-Fi address from
`hostname -I` in place of the example below.

```bash
python -m tools.explore_beta --host 192.168.1.42 --port 8000
```

Everyone opens the same host URL, such as `http://192.168.1.42:8000`,
on their own device. Choose **Dive Together**. One person selects Regional
or Global and hosts. Others enter a name and the six-character code.
Start with 2–10 players. Each of seven prompts has a shared 25-second
deadline. Skipping or submitting an accepted answer locks the turn.
The group moves on early when everyone finishes. The final leaderboard
includes ties. A host can return everyone to the lobby for another game.

The ocean during play follows prompt number. Only the final results show
earned depths. Refresh the same tab to resume. Leaving hands hosting to
the next player. A disconnected player can still time out. Rooms expire
after 30 minutes without an action and disappear on server restart.
The beta polls roughly once per second and uses one in-memory server
process. Keep the server on a trusted network. Public hosting and
cross-worker room storage are outside this beta.

## Pressure Run

Open Multiplayer and select Pressure Run before hosting. Each diver gets a
colour that stays with them through rematches. The lobby shows the group,
and each device follows its own manta during play.

Start with three lives. The clock drops from 22 to 10 seconds over seven
rounds. A skip, timeout or duplicate costs a life. Two spellings that match
the same answer count as a duplicate. Only unique answers score. A unique
Rare or Trench answer charges one shield against the next loss. Shields
do not stack. Eliminated players can follow the remaining prompts.

The game ends when at most one diver survives or the seventh round closes.
Remaining lives determine placement, then total points. An exact tie shares
first place. The original Dive Together mode keeps the 25-second timer and
score-only ranking.
