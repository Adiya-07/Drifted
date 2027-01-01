"""Structural audit of the full Global Explore pool (not semantic certification)."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from engine import explore_aliases, explore_challenges, global_content, pools, practice
from engine.catalog import build_catalog, normalize


# A short bank is not necessarily incomplete: these prompts describe fixed,
# bounded lists. The count is still reported, but do not pad with invalid rows.
BOUNDED_SMALL_BANKS = {
    'global-geo-land-names', 'global-geo-oceania',
    'global-geo-one-neighbour', 'global-geo-south-america',
}


def runtime_catalog(beta_data, *, expansion=True):
    catalog=build_catalog(beta_data)
    mapping=pools.load(beta_data,catalog)
    if mapping is None:
        raise ValueError('Use the data directory produced by tools.explore_beta')
    explore_aliases.apply(catalog)
    from engine import geography
    geography.align_legacy(catalog)
    mapping=explore_challenges.extend(catalog,mapping)
    mapping=global_content.extend(catalog,mapping)
    if expansion:
        from engine import global_expansion
        global_expansion.apply(catalog, mapping)
    geography.extend(catalog, mapping)
    from engine import everyday
    everyday.extend(catalog, mapping)
    return catalog,mapping


def audit(catalog,mapping):
    """Report every ordinary Global prompt, label collisions and template concentrations."""
    bulk=any(q['id']=='bulk-music-genres' for q in catalog['questions'])
    questions=[q for q in catalog['questions'] if mapping[q['id']] in {'global','shared'}
               and not q.get('parent_questions') and not (bulk and q['id']=='p4-music-genres')]
    groups=defaultdict(list)
    for q in questions:groups[practice.theme_for(q)].append(q)
    results={}; issues=[]
    for theme,rows in sorted(groups.items()):
        families=Counter(practice.question_family(q) for q in rows)
        sizes=[]; reviewed=0; canonical=0; alias_count=0
        for q in rows:
            sizes.append(len(q['answers'])); canonical+=len(q['answers'])
            reviewed+=bool(q.get('review_only'))
            owners=defaultdict(set)
            for answer in q['answers']:
                if not answer['source_ids'] or any(s not in catalog['sources'] for s in answer['source_ids']):
                    issues.append({'question':q['id'],'kind':'missing_source','answer':answer['id']})
                owners[normalize(answer['name'])].add(answer['id'])
                for alias in answer['aliases']:
                    if alias['basis']=='reviewed':
                        owners[normalize(alias['text'])].add(answer['id']);alias_count+=1
            conflicts=sum(len(ids)>1 for ids in owners.values())
            if conflicts:issues.append({'question':q['id'],'kind':'ambiguous_labels','count':conflicts})
            if not q['answers']:issues.append({'question':q['id'],'kind':'empty_bank'})
        results[theme]={'questions':len(rows),'canonical_memberships':canonical,'reviewed_aliases':alias_count,
                        'minimum_bank':min(sizes),'small_banks_under_20':sum(n<20 for n in sizes),
                        'small_bank_questions':[{'id':q['id'],'answers':len(q['answers'])} for q in rows if len(q['answers'])<20],
                        'bounded_small_banks':[q['id'] for q in rows if len(q['answers'])<20 and (q['id'] in BOUNDED_SMALL_BANKS or q.get('geo_family'))],
                        'open_small_bank_questions':[q['id'] for q in rows if len(q['answers'])<20 and q['id'] not in BOUNDED_SMALL_BANKS and not q.get('geo_family')],
                        'review_only_questions':reviewed,'template_families':len(families),
                        'largest_family':max(families.values()),'repeated_families':{k:v for k,v in families.items() if v>1}}
    return {'scope':'structural audit, not human-reviewed semantic coverage','questions':len(questions),
            'memberships':sum(r['canonical_memberships'] for r in results.values()),'themes':results,'issues':issues}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--beta-data',type=Path,default=Path('build/beta/data'))
    p.add_argument('--out',type=Path)
    args=p.parse_args(); report=audit(*runtime_catalog(args.beta_data))
    text=json.dumps(report,indent=2,ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(text+'\n',encoding='utf-8')
    print(text)
    # Ambiguities intentionally remain advisory; missing sources and empty banks are invalid.
    if any(i['kind']!='ambiguous_labels' for i in report['issues']):raise SystemExit(1)

if __name__=='__main__':main()
