# Sports and Everyday Life review — 2026-12-28

The regional inventory target is reached: 282 prompts across seven themes, of which 175 are new isolated review prompts. Science and Animals & nature remain shared. No live activation.

| Theme | Existing | New prompts | New memberships | Known-label checks | Negative controls |
|---|---:|---:|---:|---:|---:|
| Sports | 3 | 37 | 1,737 | 10,905 | 111 |
| Everyday life | 4 | 36 | 1,545 | 5,689 | 108 |

All known labels map to their intended identity, and none of these fixed negative controls directly accepts. Three focused tests pass, including a 73-prompt isolated build preserving all 172 baseline fingerprints. Not an independent accuracy measure; full CI and human review remain pending.

The 3,444 candidate rows in final-source-packs are bounded Wikidata CC0 structured factual records, with QIDs, multilingual labels, exact query definitions and response hashes. Sparse banks and unsuccessful queries are recorded but not counted. Sports use explicit sport/occupation, award, team or event claims; Everyday Life uses explicit type, industry, product and India location/origin/HQ claims. These predicates can still contain incomplete or erroneous facts; historical entities may be present. Unused categories remain evidence, not activated questions. No claim that all companies are currently trading or all players are active.

Source QA: withhold the global Elsevier, Emlyon, Gulf Oil and Smart Bazaar records from mismatched categories. Add the common software/IT services answers using the companies' own factual pages; exact references are in the preview module. P. V. Sindhu aliases are from Wikidata Q448360, response hash b1dd2478c93b4fab1e0394d6503e97e1598deac81e964a3894cc50f2a794e494 (also includes Q381138). Dhyan Chand's common name is confirmed by the IOC: https://www.olympics.com/ioc/news/fih-hockey-world-cup-winners-list-champions. Source labels and curated aliases are enabled solely in the unranked preview; they are not broad human approval. No rarity calibration.

Local recognition playtest:

```bash
python -m tools.india_final_preview sports --summary
python -m tools.india_final_preview sports --count 7
python -m tools.india_final_preview lifestyle --summary
python -m tools.india_final_preview lifestyle --count 7
```

Optional isolated shadow: append `--shadow-out build/sports-review` or use a fresh lifestyle-review path. Recollect a new source snapshot using `python -m tools.india_final_collect --out /tmp/drifted-final-new`. Network and dataset changes may produce different results. Keep active data and archive snapshots unchanged.
