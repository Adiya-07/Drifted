"""Collect voluntary, private Global first-answer recall; never modify scores or rarity."""
import argparse
from collections import Counter, defaultdict
import json
import random
from functools import lru_cache
from pathlib import Path
import uuid

from engine.catalog import question_fingerprint
from engine.casual_global import MENU, playable
from engine.practice import theme_for
from engine.explore_match import ExploreMatcher
from tools.culture_playtest import collect
from tools.global_audit import runtime_catalog


# Frozen cohort from the Phase 13B runtime audit; repaired questions remain eligible.
WEAK_COHORT = frozenset({
    'global12-culture-flag',
    'global12-food-beer',
    'global12-food-breakfast-cereal',
    'global12-food-chocolate',
    'global12-food-citrus',
    'global12-food-coffee',
    'global12-food-cooking-method',
    'global12-food-poultry',
    'global12-food-pudding',
    'global12-food-soft-drink',
    'global12-language-figure-of-speech',
    'global12-language-punctuation',
    'global12-lifestyle-bedding',
    'global12-lifestyle-brush',
    'global12-lifestyle-clock',
    'global12-lifestyle-cosmetic',
    'global12-lifestyle-floor-covering',
    'global12-lifestyle-saw',
    'global12-lifestyle-screw',
    'global12-lifestyle-skirt',
    'global12-literature-drama',
    'global12-music-brass',
    'global12-music-keyboard',
    'global12-nature-ape',
    'global12-nature-bee',
    'global12-nature-fly',
    'global12-science-chemistry',
    'global12-science-telescope',
})
PRIORITY_THEMES = frozenset({"nature", "lifestyle", "gaming", "cinema"})
RELIABILITY_THEMES = frozenset({"culture", "lifestyle", "sports", "music"})


def sample_questions(selected, focus, limit, rng=None):
    """Balanced random sampling across eligible themes, without revealing answers."""
    rng = rng or random.SystemRandom()
    groups = defaultdict(list)
    for qid, q in selected.items():
        theme = theme_for(q)
        if (focus == "weak" and qid not in WEAK_COHORT) or (
                focus == "priority" and theme not in PRIORITY_THEMES) or (
                focus == "reliability" and theme not in RELIABILITY_THEMES):
            continue
        groups[theme].append(qid)
    for ids in groups.values():
        rng.shuffle(ids)
    themes = sorted(groups)
    rng.shuffle(themes)
    chosen = {}
    while themes and len(chosen) < limit:
        for theme in list(themes):
            qid = groups[theme].pop()
            chosen[qid] = selected[qid]
            if not groups[theme]:
                themes.remove(theme)
            if len(chosen) == limit:
                break
    return chosen


def menu_theme(q):
    return MENU[q['id']][0] if q['id'] in MENU else theme_for(q)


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
            by_question[qid][status]+=1;by_theme[menu_theme(q)][status]+=1
    if not seen:raise ValueError('No current valid playtest receipts')
    # No raw answers, participant IDs or individual choices leave the local study.
    return {'study':'global-voluntary-first-answer','participants':len({p for p,_ in seen}),
            'stale_rows':stale,'duplicate_rows':duplicate,'themes':dict(by_theme),
            'questions':dict(by_question),'note':'Acceptance and unresolved counts only, not verified accuracy or measured rarity.'}


def private_path(path):
    """Local study files must be outside the repository or in its ignored study directory."""
    root = Path(__file__).resolve().parents[1]
    path = path.resolve()
    if path.is_relative_to(root) and not path.is_relative_to(root / 'local-playtests'):
        raise ValueError('Use local-playtests/ or a private directory outside the repository')
    return path


def selected_questions(catalog, mapping, theme=None):
    selected = {q['id']:q for q in catalog['questions']
                if mapping[q['id']] in {'global','shared'} and not q.get('parent_questions')
                and (theme is None or theme_for(q) == theme)}
    if 'bulk-music-genres' in selected:
        selected.pop('p4-music-genres', None)
    return selected


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['collect','summarize'])
    parser.add_argument('--beta-data',type=Path,default=Path('build/beta/data'))
    parser.add_argument('--directory',type=Path,default=Path('local-playtests/global'))
    parser.add_argument('--theme')
    parser.add_argument('--focus',choices=['all','weak','priority','reliability'],default='all',
                        help='Collection only: all themes, original 28 weak banks, Phase 13C priorities, or Phase 13D reliability themes')
    parser.add_argument('--limit',type=int,default=12)
    args=parser.parse_args()
    if not 1<=args.limit<=50:parser.error('Choose 1–50 prompts')
    catalog,mapping=runtime_catalog(args.beta_data)
    selected = {k:q for k,q in selected_questions(catalog,mapping).items()
                if args.theme is None or menu_theme(q) == args.theme}
    args.directory=private_path(args.directory)
    if not selected:parser.error('No matching Global prompts')
    if args.action=='collect':
        offered = {q['id']: q for q in playable(selected.values(), mapping)}
        sampled=sample_questions(offered,args.focus,args.limit)
        if not sampled:parser.error('No matching prompts for this study focus')
        prompts = {k:q['practice_prompt'] for k,q in sampled.items()}
        originals = {k:selected[k] for k in sampled}
        collect(catalog,args.directory,select=lambda _:originals,limit=args.limit,prompts=prompts)
    else:
        if args.focus != 'all':parser.error('--focus applies to collect only; summaries include all current receipts')
        print(json.dumps(summarize(catalog,selected,args.directory),indent=2))

if __name__=='__main__':main()
