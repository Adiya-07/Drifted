"""Private, blinded human review of voluntary Global player receipts.

No answer data or game votes are written. Freeze a review packet at the current
question fingerprints and ask an independent reviewer to label it before running
evaluation. A completed packet is a user-supplied benchmark, not automatically
certified as independent.
"""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
import uuid

from engine.catalog import normalize, question_fingerprint
from engine.explore_match import ExploreMatcher
from engine.practice import theme_for
from tools.global_audit import runtime_catalog
from tools.global_playtest import private_path, selected_questions

SCHEMA = 'global-player-review-v1'
LABELS = ('verdict', 'expected_names', 'evidence_url')
VISIBLE = ('case_id', 'question_id', 'prompt', 'scope', 'answer', 'fingerprint')


def receipts(catalog, selected, directory):
    """Return opaque case IDs, excluding stale/duplicate/skipped exposures."""
    cases = {}
    seen = {}
    fingerprints = {}
    stats = Counter()
    for path in sorted(directory.glob('*.jsonl')):
        for line in path.read_text(encoding='utf-8').splitlines():
            row = json.loads(line)
            qid = row['question_id']
            q = selected.get(qid)
            if q is None:
                stats['stale'] += 1
                continue
            if qid not in fingerprints:
                fingerprints[qid] = question_fingerprint(catalog, q)
            fp = fingerprints[qid]
            if row['fingerprint'] != fp:
                stats['stale'] += 1
                continue
            participant = uuid.UUID(hex=row['participant']).hex
            raw = row['raw']
            if not isinstance(raw, str) or len(raw) > 160:
                raise ValueError('Invalid receipt answer')
            key = (participant, qid)
            if key in seen:
                if seen[key] != raw:
                    raise ValueError('Conflicting first answers for one participant/question')
                stats['duplicate'] += 1
                continue
            seen[key] = raw
            if not raw.strip():
                stats['skipped'] += 1
                continue
            case_id = hashlib.sha256((participant + ':' + qid + ':' + fp).encode()).hexdigest()
            cases[case_id] = dict(case_id=case_id, question_id=qid, prompt=q['prompt'],
                                  scope=q.get('accepted_scope', ''), answer=raw, fingerprint=fp)
    stats['participants'] = len({participant for participant, _ in seen})
    stats['reviewable'] = len(cases)
    return cases, dict(stats)


def digest(cases):
    immutable = [cases[k] for k in sorted(cases)]
    return hashlib.sha256(json.dumps(immutable,sort_keys=True,ensure_ascii=False,
                                     separators=(',',':')).encode()).hexdigest()


def prepare(catalog, selected, directory):
    cases, stats = receipts(catalog, selected, directory)
    if not cases:
        raise ValueError('No current nonblank voluntary player responses to adjudicate')
    # No matcher output, rarity, participant UUID or accepted-answer list is exposed.
    return {'schema':SCHEMA,'digest':digest(cases),
            'instructions':'Review independently without game output or bank lookup. '
            'For each answer enter valid, invalid or uncertain; for valid supply factual '
            'expected_names (one or more spellings of the same identity). Cite an evidence URL '
            'for each decided row. Keep immutable fields unchanged; do not share without consent.',
            'reviewer_attests_independent':False,
            'receipt_stats':stats,
            'rows':[dict(cases[k],verdict='',expected_names=[],evidence_url='') for k in sorted(cases)]}


def evaluate(catalog, selected, directory, packet):
    if packet.get('schema') != SCHEMA or packet.get('reviewer_attests_independent') is not True:
        raise ValueError('Reviewer must explicitly attest independent review')
    cases, stats = receipts(catalog, selected, directory)
    chosen = {}
    labels = {}
    for row in packet['rows']:
        if set(row) != set(VISIBLE) | set(LABELS):
            raise ValueError('Unexpected review fields')
        key = row['case_id']
        if key in chosen or key not in cases:
            raise ValueError('Duplicate, stale or unknown review case')
        immutable = {k:row[k] for k in VISIBLE}
        if immutable != cases[key]:
            raise ValueError('Review changed immutable receipt data')
        chosen[key] = immutable
        verdict = row['verdict']
        expected = row['expected_names']
        if verdict not in {'valid','invalid','uncertain'}:
            raise ValueError('Every row needs an explicit verdict (uncertain allowed)')
        if not isinstance(expected,list) or any(not isinstance(n,str) or not normalize(n) or len(n)>160 for n in expected):
            raise ValueError('Invalid expected identity labels')
        if (verdict == 'valid') != bool(expected):
            raise ValueError('Valid rows need expected identity; other verdicts must have none')
        url = row['evidence_url']
        if not isinstance(url,str):
            raise ValueError('Invalid evidence URL')
        if verdict != 'uncertain' and (urlsplit(url).scheme not in {'http','https'} or not urlsplit(url).hostname):
            raise ValueError('Decided labels need an evidence URL')
        labels[key] = (verdict, expected)
    if not chosen or packet['digest'] != digest(chosen):
        raise ValueError('Review packet rows changed since freeze')
    by_theme = defaultdict(Counter)
    total = Counter()
    @lru_cache(maxsize=8)
    def matcher(qid):
        return ExploreMatcher(selected[qid])
    for k, row in chosen.items():
        qid = row['question_id']
        verdict, expected = labels[k]
        if verdict == 'uncertain':
            outcome = 'uncertain'
        else:
            m = matcher(qid).validate(qid, row['answer'])
            direct = m['status'] == 'accepted'
            names = [m['answer']['name']] if direct else [a['name'] for a in m.get('candidates',[])]
            hit = bool(set(map(normalize,names)) & set(map(normalize,expected)))
            if verdict == 'invalid':
                outcome = 'false_accept' if direct else 'negative_suggestion' if m['status'] in {'confirm','ambiguous'} else 'negative_rejected'
            else:
                outcome = 'direct_correct' if direct and hit else 'direct_identity_review' if direct else 'correct_suggestion' if hit and m['status'] in {'confirm','ambiguous'} else 'not_recognized'
        by_theme[theme_for(selected[qid])][outcome] += 1
        total[outcome] += 1
    def metrics(counts):
        valid=sum(counts[k] for k in ('direct_correct','direct_identity_review','correct_suggestion','not_recognized'))
        invalid=sum(counts[k] for k in ('false_accept','negative_suggestion','negative_rejected'))
        return {'valid':valid,'invalid':invalid,'uncertain':counts['uncertain'],
                'recognition_pct':round(100*(counts['direct_correct']+counts['correct_suggestion'])/valid,2) if valid else None,
                'direct_false_accepts':counts['false_accept'],'outcomes':dict(counts)}
    # No raw answer, case ID, source URL or reviewer identity leaves the summary.
    return {'scope':'Voluntary human-labeled recall; independence is reviewer-attested, not independently certified.',
            'frozen_cases':len(chosen),'questions':len({r['question_id'] for r in chosen.values()}),
            'current_receipt_stats':stats,'totals':metrics(total),
            'themes':{k:metrics(v) for k,v in sorted(by_theme.items())}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','evaluate'])
    p.add_argument('--beta-data',type=Path,default=Path('build/beta/data'))
    p.add_argument('--directory',type=Path,default=Path('local-playtests/global'))
    p.add_argument('--packet',type=Path,default=Path('local-playtests/global-review.json'))
    args=p.parse_args()
    directory=private_path(args.directory)
    packet=private_path(args.packet)
    catalog,mapping=runtime_catalog(args.beta_data)
    selected=selected_questions(catalog,mapping)
    if args.action=='prepare':
        doc=prepare(catalog,selected,directory)
        packet.parent.mkdir(parents=True,exist_ok=True)
        with packet.open('x',encoding='utf-8') as f:
            json.dump(doc,f,ensure_ascii=False,indent=2)
        print('Saved private blinded packet with',len(doc['rows']),'cases. No game data modified.')
    else:
        print(json.dumps(evaluate(catalog,selected,directory,json.loads(packet.read_text(encoding='utf-8'))),indent=2))


if __name__=='__main__':
    main()
