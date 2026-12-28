"""Explicitly reviewed multilingual label candidates for the isolated Food banks."""
from pathlib import Path
import csv,json
from engine.catalog import normalize

ROOT=Path(__file__).resolve().parents[1]
PLAN=ROOT/"docs"/"planning"
LEDGER=PLAN/"food-native-alias-preview.csv"

def load_aliases():
    labels={}
    for file in (PLAN/"source-packs").glob("food-*/candidates.jsonl"):
        for line in file.read_text(encoding="utf-8").splitlines():
            row=json.loads(line)
            for lang, value in row["labels"].items():
                labels.setdefault((row["entity_id"],lang),set()).add(value)
    out={}
    with LEDGER.open(encoding="utf-8",newline="") as f:
        for row in csv.DictReader(f):
            key=(row["question_id"],normalize(row["canonical"]))
            label=row["label"]
            if (row["language"]=="en" or label not in labels.get((row["entity_id"],row["language"]),set())
                    or row["source_url"]!="https://www.wikidata.org/wiki/"+row["entity_id"].removeprefix("wd:")
                    or not normalize(label)):
                raise ValueError("Unverified multilingual preview alias")
            out.setdefault(key,[]).append(label)
    return out
