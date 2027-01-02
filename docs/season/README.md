# January Daily Dives

The [calendar](../../data/daily-season.tsv) covers January 3 through February 1, 2027 in Asia/Kolkata. Each row orders seven existing prompts. The 30 rows use 62 different prompts and retain the seven-day cooldown. The calendar changes the order only when it matches the day's eligible set. Published rounds and recent custom history take precedence. Existing deployments must load this revision before publication. No production database migration or advance voting is needed.

Each [featured answer](../../data/daily-gems.tsv) has an editorial note. The same prompt reuses its featured answer. Gems are for discovery and do not grant bonus points. At publication, the server freezes the note with the slot and sends it to the client only once that prompt is resolved. The open repository contains the calendar and answers, so avoid reading those files before playing. The in-game share text omits both.

The five existing tiers remain Obvious, Familiar, Uncommon, Rare and Trench. Unmeasured starter points, editorial estimates and partially calibrated results are identified separately. The synthetic run used an isolated temporary database and supplied no votes to live games. Hand review covered prompt wording, order, the featured choices and notes. It did not validate every bank entry or rarity weight.

## Judging checks

Run from the project root with the normal backend dependencies.

```sh
python -m tools.daily_recall
python -m tools.daily_recall --season
python -m unittest discover -s tests -p 'test_daily_season.py'
```

Both commands emit one TSV record per guess including the matched name or suggestions. The [issue log](judging.tsv) records every initial direct miss. No invalid guess was directly accepted. Four misses in the scheduled sample offered the correct singular form.

| Editorial sample | Prompts | Valid guesses accepted directly | Invalid guesses rejected |
| --- | ---: | ---: | ---: |
| Base catalog | 50 | 142 / 155 | 45 / 45 |
| January calendar | 62 | 136 / 157 | 43 / 43 |

The first 200 guesses were written from prompts and labeled before running the strict Daily matcher. Guesses in existing top-level TSV guess columns were filtered. The seasonal sample keeps 158 eligible rows and adds 42 for remaining scheduled prompts after editorial work on featured answers. The samples overlap and are developer-authored. Neither represents independent human validation. A suggestion requiring confirmation is a direct miss. Accepted names were inspected separately for identity. The script measures direct status and does not automatically adjudicate synonyms. Preserve these fixtures for regression testing and collect new unseen guesses for any future release decision.
