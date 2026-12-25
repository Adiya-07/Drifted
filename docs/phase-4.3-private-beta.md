# Phase 4.3 — Private beta readiness

The game already has enough prompts for a small pilot. This phase does not
change the frontend, rarity policy, timer, question bank or South India-first
rotation. It provides a repeatable way to assess real difficulty, answer
coverage and the gradual calibration transition before adding game modes.

## Start a clean pilot

Use a dedicated local database, separate from developer games, synthetic
fixtures and public-research candidate data. From the project root in
PowerShell:

```powershell
python -m pip install -r requirements.txt
$env:TEAKADAI_RARITY_DB = "build/beta/rarity.sqlite3"
$env:TEAKADAI_REVIEWS_DB = "build/beta/reviews.sqlite3"
$env:TEAKADAI_SESSIONS_DB = "build/beta/sessions.sqlite3"
python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open http://127.0.0.1:8000 in a separate browser profile for each participant
on the operator's machine. Do not clear a participant's profile between days;
their guest token is their only way to resume. Do not send the SQLite files,
tokens, logs or moderation dashboard to players. This is a supervised local
pilot, not a publicly hosted beta. Remote access requires a separate
deployment and security review; don't expose the development server to the
internet.

Recruit a small group across Tamil, Malayalam, Telugu and Kannada speakers,
ideally 12–20 people initially. Ask for consent to use their anonymous game
observations and voluntary correction reports to improve the game. No names,
emails, phone numbers or other personal information in the game or notes.
Play one daily dive each day for a week or two; practice is fine for checking
input variations and reporting missing answers but does not count towards
rarity. Ask players which prompt felt hard to answer at all, which correct
answer was rejected, whether the suggested spelling was right, and which
rarity result seemed surprising. Don't show the answer banks, rarity priors
or other players' picks before a daily. Invite native speakers to review
the specific flagged variants, including Romanized spellings.

## Run the audit

Use the same database paths you configured for the server, in another terminal:

```powershell
python -m engine --rarity-db build/beta/rarity.sqlite3 --reviews-db build/beta/reviews.sqlite3 playtest-audit --summary-only
python -m engine --rarity-db build/beta/rarity.sqlite3 --reviews-db build/beta/reviews.sqlite3 playtest-audit
```

The first command is a compact JSON overview, the second includes all
questions ordered by pending report occurrences. Keep any redirect/output in
the ignored build directory. It is a private operator tool, not a web route
or public leaderboard. Both database connections are read-only; the command
does not initialize missing stores or finalize expired games. The two stores
are read at separate consistent snapshots, which can differ slightly during
active play. Run after a game session for the most consistent view.

- **Daily difficulty:** v4 explicit opened windows only. Accepted, skipped,
  persisted timeout, unresolved and acceptance among resolved windows.
  An unopened position that expires at midnight never counts as exposure.
  Active or elapsed-but-unfinalized windows are unresolved. Older timing
  policies lack explicit open events and are excluded from these rates.
  A high skip/timeout rate can indicate a hard prompt, UI trouble or
  distraction; it is not a valid-answer recognition error rate.
- **Review queue:** counts of distinct normalized reports, repeated
  occurrences, pending not-found/confirmation/ambiguous reports, and decisions.
  Reports that use an older fingerprint are separated, not counted against
  the latest catalog. Occurrences are not unique people or all failed attempts.
  A real answer still needs evidence before approval.
- **Rarity calibration:** counts of first accepted observations per exact
  question fingerprint, distinct observed answer entities, sample stage,
  distance to the 700-observation cutoff, current reward tier availability
  and ceiling. No answer-level counts, answer names, player IDs, guest
  tokens or raw feedback are returned. Rewards here are a live projection
  using the current catalog and actual observations, not a change to any
  frozen daily. The command cannot distinguish synthetic/demo votes from
  real people; keep the stores separate. A missing database is explicitly
  flagged instead of implying that there were zero real responses.
- **Native-script coverage:** number of canonical answer entries with at
  least one unambiguous, exact strict-match spelling containing a letter
  in each Tamil, Telugu, Kannada or Malayalam Unicode block. Pending
  aliases and ambiguous normalized labels do not count. It is a code-level
  coverage metric, not a native-speaker translation audit; one entry can
  support several scripts, and entities repeated across questions count
  separately.

No raw private report content is printed by the audit. Even aggregates
from a small cohort can reveal information, so keep this output private.
The existing locally trusted review tool is available to inspect original
unresolved spellings only when needed:

```powershell
python -m engine --reviews-db build/beta/reviews.sqlite3 reports --state pending
```

Follow the existing evidence-backed review/stage workflow in README. Prior
fingerprints remain available for historical analysis. Publishing an alias
or new answer changes the fingerprint and will start a new exact-snapshot
calibration bucket, not silently mix old and new counts.

## Pilot success goals (not measured yet)

- Most participants get at least five of the seven daily prompts correct.
- Review each legitimate missing-answer report or confusing spelling; no
  unverified report is automatically added to the answer bank.
- Check any repeatedly skipped prompts with regional speakers, keeping
  the 25-second timer and rarity challenge in mind.
- All four language groups can input examples in native and Romanized forms.
- Track whether the same prompt remains problematic after corrections.
- Keep provisional rarity descriptions honest. 12–20 testers playing
  over a week or two will not produce 700 independent observations per
  question, much less a representative player population. No statistical
  claim of accurate measured rarity follows from this pilot.

A clean no-observation audit of the current catalog has 101 ordinary
questions, 6,511 canonical question-answer entries, and all 101 with a
provisional Trench option. The strict script audit counts 134 Tamil,
63 Telugu, 54 Kannada and 53 Malayalam answer entries. These are not
counts of speakers, correct translations, or observed popularity.
The script coverage is still low and is a high-priority review target.

Automated tests use temporary, disposable data only. Actual beta participation,
deployment, language review and calibration remain outstanding.
After a pilot can run reliably, the next player-facing phase can expose
personal dive history and completed-dive-only answer exploration.
