"""Audit user-exported Wikidata JSONL without treating candidates as answers.

Run from the repository root with the directory holding the eight exports:
    python -m tools.audit_wikidata_candidates /path/to/out_v2
Use the newer dishes.jsonl (or dishes(1).jsonl if both versions were uploaded).
The optional seed export is checked as a subset, not counted again.
"""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
import argparse
import csv
import hashlib
import json
import re

from engine.catalog import normalize

CATEGORIES = ('birds','mammals','fish','fruits','vegetables','spices','furniture','dishes')
ROOT = Path(__file__).resolve().parents[1]


def audit_file(path, category):
    raw = path.read_bytes()
    rows = [json.loads(line) for line in raw.decode('utf-8-sig').splitlines() if line.strip()]
    entities = {}
    exact, roman = defaultdict(set), defaultdict(set)
    for row in rows:
        identity = row['id']
        if (not re.fullmatch(r'wd:Q[1-9][0-9]*', identity) or identity in entities
                or row['category'] != category or row['source'] != 'Wikidata (CC0)'
                or row['verified'] is not False or not normalize(row['canonical'])):
            raise ValueError(f'{path.name}: invalid candidate identity/source: {identity}')
        url = row.get('source_url')
        if url and url != 'https://www.wikidata.org/wiki/' + identity[3:]:
            raise ValueError(f'{path.name}: source URL mismatch: {identity}')
        entities[identity] = row
        native = row['native']
        for value in [row['canonical'], *row['aliases_en'], *(s for labels in native.values() for s in labels)]:
            if normalize(value): exact[normalize(value)].add(identity)
        for value in (s for labels in row['romanised_unverified'].values() for s in labels):
            if normalize(value): roman[normalize(value)].add(identity)
    return entities, {
        'sha256': hashlib.sha256(raw).hexdigest(),
        'records': len(entities),
        'ambiguous_exact_keys': sum(len(v)>1 for v in exact.values()),
        'ambiguous_romanised_keys': sum(len(v)>1 for v in roman.values()),
        'native_records': {lang: sum(bool(r['native'].get(lang)) for r in rows)
                           for lang in ('hi','ta','ml','te','kn','bn','mr','gu','pa')},
    }


def summarize(directory, review_path=ROOT/'data/candidates/phase73-wikidata-reviewed.csv'):
    reports, inventories = {}, {}
    for category in CATEGORIES:
        path = directory / f'{category}.jsonl'
        if category == 'dishes' and (directory/'dishes(1).jsonl').exists():
            path = directory/'dishes(1).jsonl'
        inventories[category], reports[category] = audit_file(path, category)
    used = defaultdict(set)
    decisions = defaultdict(lambda: defaultdict(int))
    with review_path.open(encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream):
            category = row['source_id'].removeprefix('p73-wikidata-')
            qid = 'wd:' + row['source_record']
            if qid not in inventories[category]:
                raise ValueError(f'Reviewed record absent from supplied export: {category}/{qid}')
            if row['evidence_url'] != 'https://www.wikidata.org/wiki/' + qid[3:]:
                raise ValueError(f'Review evidence URL mismatch: {qid}')
            used[category].add(qid)
            decisions[category][row['kind']] += 1
    for category, report in reports.items():
        report['records_used_for_editorial_decisions'] = len(used[category])
        report['records_held_out'] = report['records'] - len(used[category])
        report['approved_answer_rows'] = decisions[category]['answer']
        report['approved_alias_rows'] = decisions[category]['alias']
    output = {'categories': reports, 'category_records_total': sum(r['records'] for r in reports.values()),
              'unique_wikidata_ids_across_categories': len(set().union(*(set(v) for v in inventories.values()))),
              'note': 'The review file is an editorial selection, not a validated exhaustive corpus. Native labels and aliases may be wrong or overly broad; automatic romanisations are never imported in bulk. Popularity is not player frequency.'}
    seed_path = directory/'dishes_seed.jsonl'
    if seed_path.exists():
        seed, _ = audit_file(seed_path, 'dishes')
        output['dish_seed_records'] = len(seed)
        output['dish_seed_in_full_export'] = len(set(seed) & set(inventories['dishes']))
        if set(seed) - set(inventories['dishes']):
            raise ValueError('Dish seed IDs missing from preferred full export')
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.directory), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
