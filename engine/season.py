"""Editorial calendar and one discovery for each featured Daily prompt."""
import csv
from datetime import date
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "data"


@lru_cache(maxsize=1)
def load():
    with (ROOT / "daily-season.tsv").open(encoding="utf8") as f:
        calendar = {date.fromisoformat(r["date"]): tuple(r["questions"].split())
                    for r in csv.DictReader(f, delimiter="\t")}
    with (ROOT / "daily-gems.tsv").open(encoding="utf8") as f:
        gems = {r["question"]: (r["answer"], r["note"])
                for r in csv.DictReader(f, delimiter="\t")}
    return calendar, gems


def order(day, planned):
    # Overrides change order only. A custom pool or live cooldown wins.
    selected = load()[0].get(day)
    return list(selected) if selected and sorted(selected) == sorted(planned) else list(planned)


def gem(day, question):
    calendar, gems = load()
    key = question["id"]
    if key not in calendar.get(day, ()) or key not in gems:
        return None
    name, note = gems[key]
    if any(a["name"] == name for a in question["answers"]):
        return {"name": name, "note": note}
    return None
