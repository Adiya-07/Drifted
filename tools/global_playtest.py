"""Collect voluntary, private Global first-answer recall; never modify scores or rarity."""
import argparse
from collections import Counter, defaultdict
import json
from functools import lru_cache
from pathlib import Path
import uuid

from engine.catalog import question_fingerprint
from engine.practice import theme_for
from engine.explore_match import ExploreMatcher
from tools.culture_playtest import collect
from tools.global_audit import runtime_catalog


def summarize(catalog, selected, directory):
    """Coverage signals only: a suggestion is unresolved until human review."""
    seen=set(); stale=duplicate=0; by_theme=defaultdict(Counter); by_question=defaultdict(Counter)
    fingerprints={}
    @lru_cache(maxsize=8)
    def matcher(qid):return ExploreMatcher(selected[qid])
    for file in sorted(directory.glob('*.jsonl')):
        for line in file.read_text(encoding='utf-8').splitlines():
            row=json.loads(line);qid=row['question_id'];q=selected.get(qid)
            if q is None:
                stale+=1;continue
            if qid not in fingerprints:fingerprints[qid]=question_fingerprint(catalog,q)
            if row['fingerprint']!=fingerprints[qid]:
                stale+=1;continue
            key=(uuid.UUID(hex=row['participant']).hex,qid)
            if key in seen:duplicate+=1;continue
            seen.add(key); raw=row['raw']
            if not isinstance(raw,str) or len(raw)>160:raise ValueError('Invalid playtest input')
            if not raw.strip():status='skipped'
            else:
                status=matcher(qid).validate(qid,raw)['status']
            by_question[qid][status]+=1;by_theme[theme_for(q)][status]+=1
    if not seen:raise ValueError('No current valid playtest receipts')
    # No raw answers, participant IDs or individual choices leave the local study.
    return {'study':'global-voluntary-first-answer','participants':len({p for p,_ in seen}),
            'stale_rows':stale,'duplicate_rows':duplicate,'themes':dict(by_theme),
            'questions':dict(by_question),'note':'Acceptance and unresolved counts only, not verified accuracy or measured rarity.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['collect','summarize'])
    parser.add_argument('--beta-data',type=Path,default=Path('build/beta/data'))
    parser.add_argument('--directory',type=Path,default=Path('local-playtests/global'))
    parser.add_argument('--theme')
    parser.add_argument('--limit',type=int,default=12)
    args=parser.parse_args()
    if not 1<=args.limit<=50:parser.error('Choose 1–50 prompts')
    catalog,mapping=runtime_catalog(args.beta_data)
    selected={q['id']:q for q in catalog['questions'] if mapping[q['id']] in {'global','shared'} and
              not q.get('parent_questions') and (args.theme is None or theme_for(q)==args.theme)}
    if not selected:parser.error('No matching Global prompts')
    if 'bulk-music-genres' in selected:selected.pop('p4-music-genres',None)
    if args.action=='collect':collect(catalog,args.directory,select=lambda _:selected,limit=args.limit)
    else:print(json.dumps(summarize(catalog,selected,args.directory),indent=2))

if __name__=='__main__':main()
