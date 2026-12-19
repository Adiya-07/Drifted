# Tea Kadai

Tea Kadai is a daily rarity trivia game built around South Indian knowledge and culture.

## Current milestone: Phase 1.3

The catalog contains 17 date-versioned questions, 465 canonical answers and 1,039 alias entries (including generated title-plus-year forms). Provisional alternate spellings are enabled in playtest mode. Scoring and the web game are still in development.

| Geography | Answers | Cinema | Answers |
| --- | ---: | --- | ---: |
| Tamil Nadu districts | 38 | Rajinikanth, 1990–2025, any language | 47 |
| Kerala districts | 14 | Dulquer Salmaan, Malayalam, 2012–2025 | 28 |
| Karnataka districts | 31 | Puneeth Rajkumar, Kannada, 2002–2022 | 34 |
| Andhra Pradesh districts | 28 | Allu Arjun, Telugu, 2001–2024 | 24 |
| Telangana districts | 33 | | |
| Total | 144 | Total | 133 |

| Director | Answers | Composer | Answers |
| --- | ---: | --- | ---: |
| Mani Ratnam, 1983–2025, any language | 29 | Anirudh Ravichander, Tamil, 2012–2025 | 39 |
| S. S. Rajamouli, 2001–2022, any language | 12 | Sushin Shyam, Malayalam, 2014–2024 | 27 |
| Jeethu Joseph, 2007–2025, any language | 19 | Ravi Basrur, Kannada, 2014–2022 | 27 |
| Upendra, 1992–2024, any language | 11 | Devi Sri Prasad, Telugu, 2018–2025 | 24 |
| Total | 71 | Total | 117 |

These new questions use the lead feature director credit, or original music composition (including guest song and background score credits). Producer/writer-only roles, singing-only credits and recycled tracks alone are not eligible. The date and original language filters are explicit. For example, Eega and Naan Ee share one film ID, while Yuva and Aayutha Ezhuthu are separately filmed productions. Kundapura Kannada is included for Ravi Basrur, and feature-length anthology segments are included for Anirudh.

The film answer sets are bounded filmography snapshots, not claims that all real-world film credits have been exhaustively identified. Lead roles, supporting roles, cameos, motion capture and song appearances in features count. Narration-only roles, shorts, documentaries, series, producer-only credits and titles outside the prompt's date/language limits are excluded. Separately filmed language productions with distinct titles are separate entries; approved dub names are aliases.

## Quick start

Python 3.10 or newer is sufficient. The local catalog and test suite require no third-party packages or network access.

```sh
python -m engine build
python -m engine audit
python -m engine questions
python -m unittest discover -s tests -v
python -m engine check district-tn Kovai --playtest
python -m engine check cinema-rajinikanth "Ra.One"
python -m engine check cinema-rajinikanth "Yejaman"
python -m engine check cinema-allu-arjun "DJ" --playtest
python -m engine check cinema-dulquer-salmaan "Kalki 2898 AD"
```

Use python3 if that is the installed command on your machine. On Windows terminals with encoding issues, enable UTF-8 with `$env:PYTHONUTF8 = "1"` in PowerShell.

The matcher recognizes canonical titles and reviewed aliases by default. Add `--playtest` for provisional spelling, transliteration and native-language aliases. Possible typos are suggestions requiring confirmation. Ambiguous titles return candidates including the release year and languages.

## Source discovery and review

Phase 1.2 added a reusable film/credit model and live Wikidata cast discovery. Phase 1.3 extends discovery to principal film directors and composers (Wikidata P57 and P86), with the same review-only workflow. The P86 query is broader than score/song subtypes, so external credits still need independent verification.

```sh
python -m engine discover-films cinema-rajinikanth --output build/rajinikanth-candidates.json
python -m engine discover-films cinema-allu-arjun --output build/allu-arjun-candidates.json
python -m engine discover-films cinema-mani-ratnam --output build/mani-ratnam-candidates.json
python -m engine discover-films cinema-anirudh-ravichander --output build/anirudh-candidates.json
```

The optional discovery command queries the public Wikidata Query Service. No API key is needed. You can supply previously downloaded SPARQL JSON using `--from-json path/to/results.json` rather than accessing the network. Discovery groups records by Wikidata entity identifier, retains missing dates and languages for investigation, flags possible scope mismatches, and suggests existing catalog matches by normalized title. It never changes approved data or publishes new answers.

The four queries were run successfully during Phase 1.2 on 19 December 2026 and returned 260 candidate entities (160 Rajinikanth, 40 Dulquer Salmaan, 36 Puneeth Rajkumar, 24 Allu Arjun). The snapshots in `data/candidates/` are retained as captured before the follow-up reviews. They include films outside the question windows, incomplete records and potential incorrect credits. Title matches are only hints. For example, Wikidata returned the Japanese release year for Muthu; the question uses the original film's release year. Some actor credits were not corroborated.

`data/candidate_reviews.csv` records follow-up decisions for the 20 initially unmatched candidates requiring review, including alias additions, confirmed exclusions and unverified credits requiring further investigation. Approved and provisional aliases are stored separately by status. Other title-matched candidate rows have not all been independently researched. The seed datasets use credited filmography reference lists as documented in the manifest; Wikidata supplements those sources and is not assumed complete.

Phase 1.3 captured eight more queries (255 candidate entities) on 19 December 2026. The new reports retain the requested credit kinds. The candidate counts vary substantially: for example, Ravi Basrur has only 10 Wikidata candidates across all dates and languages, fewer than the 27 in the scoped seed. This is why discovery supplements, rather than replaces, the source filmographies. The 19 initially unmatched candidates needing review are documented in `data/creator_candidate_reviews.csv`. Eight verified alternate titles/spellings were added; other records include original-language exclusions, unverified credits, future films, duplicate entities and partial directing credits. These decisions do not imply that every title-matched candidate or seed credit was independently verified against primary credits.

Wikidata structured data is released under CC0. See [Wikidata licensing](https://www.wikidata.org/wiki/Wikidata:Licensing) and [data access](https://www.wikidata.org/wiki/Wikidata:Data_access). Filmographic records contain factual titles, dates, language and credit classifications. Source URLs identify the directories, actor sites, filmographies and cross-checks consulted. Site text, movie artwork and other copyrighted media are not redistributed.

## Data model

- `data/manifest.json` — versioned question scope, source references, expected count and (for filmography questions) person ID, release year window, original language and eligible credit types.
- `data/answers.csv` and `data/aliases.csv` — canonical geography records and optional aliases.
- `data/films.csv` — reusable stable IDs, title, original release year, languages and format.
- `data/film_credits.csv` — mappings from film to credited person, credit type and source IDs.
- `data/film_aliases.csv` — alternate titles and spelling/review status keyed by film ID.
- `data/candidates/`, `data/candidate_reviews.csv` and `data/creator_candidate_reviews.csv` — review-only cross-checks, never used directly for accepted answers.
- `data/review-template.csv` — provide a question ID, an answer, intended canonical name and source when available.
- `build/catalog.json` — deterministic generated catalog. Edit the source data and rebuild. This file is ignored by Git.

Film answers are generated automatically by filtering credits within each question's scope. The same film may appear in multiple questions with a shared film ID and distinct question-specific answer IDs. Duplicate titles automatically get year-qualified display names and, when needed, languages. A bare ambiguous title asks the player to choose. Every eligible film accepts its canonical title plus the release year. Numeric punctuation such as `2.0` is preserved.

Preserve established IDs when names or spellings change. When a released challenge needs changes, create a new question version instead of silently changing prior scores. Changes to a dataset should update its expected answer count only after reconciling the source records.

## Testing and what's next

The audit and unit tests check five district counts, twelve cinema counts, each canonical name and alias, question scope, film credits, duplicate rows, missing references, unknown answers, year disambiguation, Unicode, and the candidate review pipeline. The live-query parser and HTTP transport are tested offline with synthetic result rows. GitHub Actions runs on Windows and Ubuntu.

The current catalog is an initial playtest bank with twelve filmographies. More actors, directors, composers and other categories will require source-backed additions and player feedback. Filmography reference lists can be incomplete or incorrect, and the year windows are intentional. Native-language aliases still require native-speaker review. No player frequency or popularity scores are invented. Rarity calculation, a production answer-review tool, database hosting, APIs and the game interface are future milestones.
