# Indian Music review — 2026-12-28

40 prompts: 10 unchanged and 30 specialist-only new drafts. 1,607 exported candidate rows, 1,581 preview memberships; 8 blocked entries/banks (including uncertain ancient-person credits and a dubbed-film witness). Sparse source queries are logged but not counted. Wikidata CC0 factual metadata only: names, exact multilingual labels, QIDs, film witnesses, bounded query and response hashes. No lyrics, audio, or copied music. Existing matcher aliases are enabled in the isolated review copy only; source labels are not human-approved. No automatic transliteration, rarity estimate, or live activation.

New topics include regional film composers, Indian performers by instrument or genre, lyricists, singers, rappers, bands, record labels, ragas and Malayalam song titles. Queries are incomplete samples; genre, occupations, original-language and instrument claims can contain mistakes. Independently review memberships and broaden ordinary answer coverage before release. Limited sources are not justification for increasing the count artificially.

Results: 10,395/10,395 known-label checks and 90/90 fixed negative controls without direct false acceptance. These are not independent accuracy estimates. All 3 focused tests pass; the isolated catalog preserves 172 baseline fingerprints. Full-suite CI is separate.

```bash
python -m tools.india_music_preview --summary
python -m tools.india_music_preview --list
python -m tools.india_music_preview --count 7
python -m tools.india_music_preview --shadow-out build/music-review
```

Recollect into a new directory using `python -m tools.india_music_collect --out /tmp/drifted-music-new`. Different source snapshots may change output. Do not overwrite live data or scores.
