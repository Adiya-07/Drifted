"""Compile source-pinned additions for the isolated Explore catalog, offline."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import zlib

from engine.catalog import normalize
from engine.global_expansion import scope_digest
from tools import bulk_animals, bulk_import
from tools import global_wordnet_preview as food, global_wordnet_artifact_preview as lifestyle
from tools.global_audit import runtime_catalog
from tools.global_playtest import selected_questions


# Match only explicit source ranks. Do not treat generic mammal membership
# as evidence for narrower questions or transfer ambiguous alternative names.
MAMMALS = {
    'bat': ('order', {'Chiroptera'}),
    'rodent': ('order', {'Rodentia'}),
    'marsupial': ('order', {'Diprotodontia', 'Didelphimorphia', 'Dasyuromorphia',
                            'Peramelemorphia', 'Paucituberculata', 'Microbiotheria', 'Notoryctemorphia'}),
    'deer': ('family', {'Cervidae'}),
    'feline': ('family', {'Felidae'}),
    'ape': ('family', {'Hominidae', 'Hylobatidae'}),
    'monkey': ('family', {'Aotidae', 'Atelidae', 'Callitrichidae', 'Cebidae',
                          'Cercopithecidae', 'Pitheciidae'}),
    'pinniped': ('family', {'Odobenidae', 'Otariidae', 'Phocidae'}),
}
# Taxonomic ranks, life stages and social roles found in lexical subtrees.
HELD_SYNSETS = {'01607609-n', '01619192-n', '01794683-n', '01861486-n',
                '02209831-n', '02217312-n', '02315079-n', '02210299-n', '02210101-n'}


def compile_pack(questions, mdd, animal):
    banks, sources, counts = {}, {}, {}
    ledger = []
    pins = json.loads((food.ROOT / 'docs/planning/bulk-animals-pilot.json').read_text())['sources']

    def bank(qid):
        return banks.setdefault(qid, dict(base=scope_digest(questions[qid]), rows=[]))['rows']

    for source, groups, stats in (bulk_animals.mdd(mdd), bulk_animals.wordnet_animals(animal)):
        if source.sha256 != pins[source.key]['sha256']:
            raise ValueError('Unexpected animal source release')
        sid = 'expand-' + source.key
        sources[sid] = dict(url=source.url, licence=source.licence, attribution=source.attribution,
                            sha256=source.sha256, blob=source.git_blob)
        if source.key == 'mdd-v2-5':
            for suffix, (rank, accepted) in MAMMALS.items():
                groups['global12-nature-' + suffix] = [
                    row for row in groups['p4-wild-mammals'] if row.facts[rank] in accepted]
        for qid, candidates in groups.items():
            candidates = [row for row in candidates if row.record not in HELD_SYNSETS]
            q = questions[qid]
            if qid in bulk_animals.EXPECTED_SCOPES and (q['prompt'], q['accepted_scope']) != bulk_animals.EXPECTED_SCOPES[qid]:
                raise ValueError('Animal prompt changed')
            if qid.startswith('global12-'):
                # A pre-existing scientific name may already identify the same species.
                occupied = {normalize(v) for a in q['answers']
                            for v in [a['name'], *[x['text'] for x in a['aliases']]]}
                candidates = [r for r in candidates if not any(normalize(v) in occupied for v in r.aliases)]
            spec = bulk_import.Question(qid, q['prompt'], q['category'], q['accepted_scope'])
            draft, evidence, report = bulk_import.compile_question(spec, candidates, {source.key: source})
            bulk_import.reserve_existing(draft, evidence, report, q, bulk_animals.REVIEWED_LINKS)
            ledger.extend(evidence)
            counts[qid] = report
            records = {r['answer_id']: r['record'] for r in evidence}
            for a in draft['answers']:
                # Keep the upstream identity for reproducible provenance and stable IDs.
                record = records[a['id']]
                link = bulk_animals.REVIEWED_LINKS.get((source.key, record))
                bank(qid).append([sid, record, a['name'], [v['text'] for v in a['aliases']],
                                  link[1] if link else None])

    for kind, path, spec in [('food', food.PACK, {}), ('artifact', lifestyle.PACK, lifestyle.SPEC)]:
        data = food.read_pack(path, **spec)
        sid = 'expand-' + kind
        meta = food.metadata(data['source'], source=data['source'], blob=data['blob_sha1'])
        sources[sid] = dict(url=data['source'], licence=data['licence'], attribution=meta['note'],
                            sha256=data['raw_sha256'], blob=data['blob_sha1'])
        repairs, held = food.repairs({'questions': list(questions.values())}, data,
                                    roots=spec.get('roots', food.ROOTS))
        if held:
            raise ValueError(f'Review WordNet conflicts before release: {held}')
        for qid, rows in repairs.items():
            original = {a['id'] for a in questions[qid]['answers']}
            for r in rows:
                target = r['id'] if r['id'] in original else None
                bank(qid).append([sid, r['id'], r['name'], [v['text'] for v in r['aliases']], target])

    # Only specific reviewed child categories may contribute canonical names.
    # Never inherit ambiguous aliases, inference chains, votes or rankings.
    rules = {
        'global-culture-languages': {
            'global-culture-sign-languages': (' sign language',),
        },
        'global12-food-dessert': {
            'p7-cakes': ('cake', 'torte', 'gateau', 'roll'),
            'global12-food-pudding': (' pudding',),
            'global12-food-pie': ('apple pie', 'blueberry pie', 'pecan pie', 'cherry pie',
                                  'pumpkin pie', 'lemon meringue pie', 'peach pie', 'rhubarb pie'),
        },
        'casual-clothing': {
            'global12-lifestyle-dress': ('dress', 'gown'),
            'global12-lifestyle-skirt': ('skirt',),
            'global12-lifestyle-coat': ('coat', 'jacket', 'parka'),
        },
        'p4-headwear': {'global12-lifestyle-hat': ('hat', 'bonnet', 'cap')},
        'casual-footwear-types': {'global12-lifestyle-shoe': ('shoe', 'pump', 'sandal', 'heel')},
    }
    for target, children in rules.items():
        used = {normalize(v) for a in questions[target]['answers']
                for v in [a['name'], *[x['text'] for x in a['aliases']]]}
        for _, _, name, aliases, _ in bank(target):
            used.update(normalize(v) for v in [name, *aliases])
        for child, endings in children.items():
            for a in questions[child]['answers']:
                name = a['name']
                if name.casefold().endswith(endings) and normalize(name) not in used:
                    bank(target).append(['@' + child, a['id'], name, [], None])
                    used.add(normalize(name))
    return dict(schema=1, sources=sources, banks=banks), counts, ledger


def write_pack(doc, out):
    raw = json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
    payload = base64.encodebytes(zlib.compress(raw, 9))
    out.write_bytes(payload)
    print('Pack SHA-256', hashlib.sha256(payload).hexdigest())
    print('Banks', len(doc['banks']), 'records', sum(len(b['rows']) for b in doc['banks'].values()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mdd', type=Path, required=True)
    p.add_argument('--animal', type=Path, required=True)
    p.add_argument('--beta-data', type=Path, default=Path('build/beta/data'))
    p.add_argument('--out', type=Path, default=Path('build/global-expansion'))
    args = p.parse_args()
    catalog, mapping = runtime_catalog(args.beta_data, expansion=False)
    doc, counts, ledger = compile_pack(selected_questions(catalog, mapping), args.mdd, args.animal)
    args.out.mkdir(parents=True, exist_ok=True)
    write_pack(doc, args.out / 'expansion.b64')
    (args.out / 'animal-ledger.json').write_text(json.dumps(ledger, ensure_ascii=False), encoding='utf8')
    (args.out / 'animal-counts.json').write_text(json.dumps(counts, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
