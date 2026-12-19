# Tea Kadai — Phase 1.1

Tea Kadai is a daily South Indian rarity trivia game in development. This milestone creates a source-backed and versioned catalog, a local answer checker, and testable data quality rules.

## What is included

- Five district questions using a snapshot reviewed on 19 December 2026.
- 144 canonical district names: Tamil Nadu (38), Kerala (14), Karnataka (31), Andhra Pradesh (28), Telangana (33).
- 250 proposed aliases, including regional writing systems, older names, and common transliterations. These are curated for playtesting and await independent native-speaker/alias verification before public use.
- Source URLs and explicit question scope, maintained in the manifest. Canonical lists were manually transcribed from retrieved directory information, then cross-checked for completeness and recent changes. Karnataka and Andhra Pradesh also use secondary transcriptions of the NIC directories as documented in the manifest.
- A reusable CSV importer with checks for duplicate IDs, duplicate canonical names, missing source references, dangling aliases and missing expected rows.
- Matching that is Unicode-aware and question-scoped. A matching alias resolves to the same ID. A possible typo requires confirmation; an ambiguous match lists candidates. A missing answer is marked not found and may be reviewed.

## Try it on Windows or Linux

Requires Python 3.10 or newer. No external packages.

Open a terminal in the extracted project directory:

```sh
python -m engine build
python -m engine audit
python -m unittest discover -s tests -v
python -m engine check district-tn Kovai --playtest
python -m engine check district-tn "கோவை மாவட்டம்" --playtest
python -m engine check district-ka Bengaluru --playtest
python -m engine check district-tn Coimbatoree --playtest
```

Use python3 instead of python if that is the Python command on your machine. The --playtest switch enables provisional aliases; canonical names and reviewed aliases work without it.

## Data maintenance

The source of truth is in data/:

- manifest.json — question IDs, versions, date, sources and expected answer counts.
- answers.csv — stable entity IDs, question membership, canonical names, and references.
- aliases.csv — alternate written forms and review status.
- review-template.csv — optional template to report missing or ambiguous input.

Preserve answer IDs if a district is renamed or an alias changes. Never quietly modify the answer set for a released daily challenge; make a new question version. Expand the sources manifest for new categories. The current importer can ingest new question and answer rows with this same schema.

All proposed aliases are explicitly marked pending review. The matcher defaults to canonical names and reviewed aliases; playtests can opt in to provisional aliases. After verifying an alias, update its basis to reviewed. Do not accept a town merely because it is the headquarters of a district. For example, Ooty is the headquarters of The Nilgiris. The district question expects The Nilgiris. Bangalore alone can refer to multiple entry names, so playtesting asks for clarification.

The built files in build/ are derived outputs, not the editable records. Rebuild after changes. The supplied build and audit can be regenerated locally.

## Dataset source and use

The primary records are factual place names. URLs identify the directories and cross-checks consulted; third-party pages and assets themselves are not redistributed. Before adding new datasets, check the source's reuse terms and record rights/attribution as appropriate. A directory snapshot is not a guarantee against future renaming or reorganization.

## Phase boundary

This is Phase 1.1. CSV ingestion, canonical coverage, conservative matching, and sample spelling handling are implemented. Live source connectors, alias review UI/workflow, fuzzy matching evaluation on independent player examples, missing-answer verification, database/API deployment, rarity estimation and the game UI remain future work. No popularity values or player statistics are fabricated.

## Help wanted

Try the checker or send us a correct answer that is missing, an accepted but unjustified answer, an alternate spelling, or a native-language correction. Specify the question and intended district. A source link is helpful when an unfamiliar answer is involved. Send the report rows or simply share the examples in chat. This is especially useful for Tamil, Malayalam, Kannada, and Telugu names and ambiguous cases. The user does not need to manually assemble full district lists.
