"""Structural audit of the full Global Explore pool (not semantic certification)."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from engine import casual_global, estimates, explore_aliases, explore_challenges, explore_review, global_content, pools, practice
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
    explore_review.apply(catalog)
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


def reward_audit(catalog, mapping):
    """Check both player menus before Daily reservations. Count shared IDs once."""
    seen = set()
    counts = {}
    issues = []
    concentrated = {}
    for pool in pools.MODES:
        questions = pools.select(catalog["questions"], pool, mapping)
        questions = explore_review.active(questions)
        if pool == "global":
            questions = list(casual_global.playable(questions, mapping))
        if any(q["id"] == "bulk-music-genres" for q in questions):
            questions = [q for q in questions if q["id"] != "p4-music-genres"]
        counts[pool] = len(questions)
        for q in questions:
            key = q["id"]
            if key in seen:
                continue
            seen.add(key)
            tiers = estimates.for_question(q)
            distribution = Counter(tiers.get(a["id"]) for a in q["answers"])
            if not distribution or set(distribution) - estimates.POINTS.keys():
                issues.append({"question": key, "kind": "missing_or_invalid_estimate"})
            elif len(distribution) == 1:
                issues.append({"question": key, "kind": "uniform_estimate"})
            elif max(distribution.values()) >= 0.90 * len(q["answers"]):
                concentrated[key] = dict(distribution)
    return {"menus": counts, "distinct_prompts": len(seen), "issues": issues,
            "at_least_90_percent_one_tier": concentrated}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--beta-data',type=Path,default=Path('build/beta/data'))
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    catalog, mapping = runtime_catalog(args.beta_data)
    report = audit(catalog, mapping)
    report["playable_rewards"] = reward_audit(catalog, mapping)
    text=json.dumps(report,indent=2,ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(text+'\n',encoding='utf-8')
    print(text)
    # Ambiguities intentionally remain advisory; missing sources and empty banks are invalid.
    if report['playable_rewards']['issues'] or any(i['kind']!='ambiguous_labels' for i in report['issues']):
        raise SystemExit(1)

if __name__=='__main__':main()
