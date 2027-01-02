"""Apply the pinned Explore expansion to an isolated beta only."""
import base64
import hashlib
import json
from pathlib import Path
import zlib

from . import estimates, explore_priors
from .catalog import normalize

PACK = Path(__file__).resolve().parents[1] / 'data/global-content/expansion.b64'
DIGEST = '403fc8a6c18ff388d3385b794c2551e2bad8e1a92a7de0e4e8574b4ca19b322d'


def scope_digest(q):
    fields = [q['id'], q['prompt'], q['accepted_scope'], q.get('suffixes', [])]
    return hashlib.sha256(json.dumps(fields, ensure_ascii=False).encode()).hexdigest()


def read_pack(path=PACK):
    payload = path.read_bytes()
    if hashlib.sha256(payload).hexdigest() != DIGEST:
        raise ValueError('Global expansion digest mismatch')
    doc = json.loads(zlib.decompress(base64.b64decode(payload)))
    if doc['schema'] != 1:
        raise ValueError('Unknown expansion format')
    return doc


def apply(catalog, mapping):
    """Validate against original banks before publishing any modified questions."""
    doc = read_pack()
    questions = {q['id']: q for q in catalog['questions']}
    if set(doc['sources']) & catalog['sources'].keys():
        raise ValueError('Duplicate expansion source')
    sources = {**catalog['sources'], **doc['sources']}
    changes = {}
    children = {}
    child_tiers = {}
    for qid, bank in doc['banks'].items():
        q = questions.get(qid)
        if (not q or mapping.get(qid) not in {'global', 'shared'} or q.get('suffixes')
                or scope_digest(q) != bank['base'] or q.get('expanded_beta')):
            raise ValueError(f'Unexpected expansion scope: {qid}')
        original = {a['id']: a for a in q['answers']}
        answers = dict(original)
        keys = {normalize(v) for a in original.values()
                for v in [a['name'], *[x['text'] for x in a['aliases']]]}
        tiers = dict(estimates.for_question(q))
        for sid, record, name, aliases, target in bank['rows']:
            if sid.startswith('@'):
                child = sid[1:]
                if child not in children:
                    child_tiers[sid] = estimates.for_question(questions[child])
                    children[child] = {a['id']: a for a in questions[child]['answers']}
                row = children[child][record]
                if row['name'] != name or aliases or target:
                    raise ValueError('Inconsistent category transfer')
                evidence = row['source_ids']
            else:
                evidence = [sid]
            if not evidence or set(evidence) - sources.keys():
                raise ValueError('Missing expansion provenance')
            for label in ([] if target else [name]) + aliases:
                key = normalize(label)
                if not key or key in keys or len(label) > 120:
                    raise ValueError(f'Conflicting expansion label: {qid}/{label}')
                keys.add(key)
            if target:
                prior = answers[target]
                if prior['name'] != name:
                    raise ValueError('Alias target changed')
                aid = target
            else:
                aid = qid + '-expand-' + hashlib.sha256((sid + ':' + record).encode()).hexdigest()[:24]
                if aid in answers:
                    raise ValueError('Duplicate expansion identity')
                prior = dict(id=aid, name=name, aliases=[], source_ids=[])
                tiers[aid] = explore_priors.expansion_tier(qid, name, sid, child_tiers.get(sid, {}).get(record))
            answers[aid] = {**prior, 'source_ids': sorted(set(prior['source_ids']) | set(evidence)),
                            'aliases': prior['aliases'] + [dict(text=v, basis='reviewed') for v in aliases]}
        updates = dict(answers=list(answers.values()), version=q['version'] + 1,
                       expected_answers=len(answers), expanded_beta=True, review_only=True,
                       explore_tiers=tiers, source_ids=sorted(set(q['source_ids']) |
                           {s for a in answers.values() for s in a['source_ids']}))
        if qid == 'global-culture-languages':
            updates['accepted_scope'] = 'Named human languages, including individual sign languages. Partial coverage.'
        changes[qid] = {**q, **updates}
    catalog['sources'] = sources
    catalog['questions'] = [changes.get(q['id'], q) for q in catalog['questions']]
