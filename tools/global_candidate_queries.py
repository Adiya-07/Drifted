"""Prepare broader, evidence-bearing Wikidata candidate queries; never activate them.

Phase 12 direct P31/P641 joins miss specialized film, museum, sporting and game
classes. These bounded candidate queries retain both actual type and actual
relationship. A reviewed candidate may become a catalog membership later.
"""
import argparse
import json
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from engine.global_content import load

QID=re.compile(r'^Q[1-9]\d*$')
# These properties represent categorical relations where a narrower value
# may be relevant. A path is evidence for review, not automatic approval.
NARROWER={'P136','P106','P641'}
PROPERTIES=NARROWER|{'P17','P495','P364','P178','P400','P31'}


def plan(question, limit=200, offset=0):
    if not 1<=limit<=500 or not 0<=offset<=10000:
        raise ValueError('Use 1–500 rows per page and an offset from 0–10000')
    rule=question['rule']
    if rule['kind']!='wikidata-direct':raise ValueError('Not a direct Wikidata scope')
    root=rule['root']
    if not QID.fullmatch(root):raise ValueError('Invalid root')
    # Read the already pinned, reviewed source scope only. Do not infer a
    # genre/sport/developer from the English prompt or user-supplied SPARQL.
    match=re.search(r'\?item\s+wdt:P31\s+wd:(Q[1-9]\d*)\s*;\s*wdt:(P\d+)\s+(?:wd:(Q[1-9]\d*)|\?root)',rule['query'])
    if not match:raise ValueError('Unrecognized source scope')
    typ,prop,claimed=match.groups()
    if (claimed and claimed!=root) or prop not in PROPERTIES:raise ValueError('Unexpected source relationship')
    type_path='?type wdt:P279* wd:'+typ+'.' if typ!='Q5' else 'FILTER(?type = wd:Q5)'
    relation=('?actual wdt:P279* wd:'+root+'.') if prop in NARROWER else 'FILTER(?actual = wd:'+root+')'
    query=f'''SELECT DISTINCT ?item ?label ?type ?actual ?links WHERE {{
      wd:{root} rdfs:label {json.dumps(rule['root_label'],ensure_ascii=False)}@en.
      ?item wdt:P31 ?type; wdt:{prop} ?actual; wikibase:sitelinks ?links.
      {type_path}
      {relation}
      OPTIONAL {{ ?item rdfs:label ?en FILTER(LANG(?en)="en") }}
      OPTIONAL {{ ?item rdfs:label ?mul FILTER(LANG(?mul)="mul") }}
      BIND(COALESCE(?en, ?mul) AS ?label)
      FILTER(BOUND(?label))
    }} ORDER BY DESC(?links) ?item ?type ?actual LIMIT {limit} OFFSET {offset}'''
    return {'question_id':question['id'],'prompt':question['prompt'],'root':root,'root_label':rule['root_label'],
            'base_type':typ,'property':prop,'limit':limit,'offset':offset,'query':query,
            'policy':'candidate-only; requires review of actual type and relationship; no rarity calibration'}


def parse(plan, raw):
    rows=json.loads(raw)['results']['bindings']
    if len(rows)>plan['limit']:raise ValueError('More records than requested')
    result=[]
    for row in rows:
        def entity(key):
            value=row[key]['value'];prefix='http://www.wikidata.org/entity/'
            if not value.startswith(prefix) or not QID.fullmatch(value[len(prefix):]):raise ValueError('Invalid entity IRI')
            return value[len(prefix):]
        label=row['label']['value'];links=int(row['links']['value'])
        if not label.strip() or len(label)>120 or links<0:continue
        actual_type=entity('type'); actual_claim=entity('actual')
        if plan['base_type']=='Q5' and actual_type!='Q5':raise ValueError('Unexpected person type')
        if plan['property'] not in NARROWER and actual_claim!=plan['root']:raise ValueError('Unexpected relationship')
        result.append({'qid':entity('item'),'name':label,'actual_type':actual_type,'actual_claim':actual_claim,
                       'property':plan['property'],'sitelinks':links,'review':'pending','source':'https://www.wikidata.org/wiki/'+entity('item')})
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--list',action='store_true')
    parser.add_argument('--question')
    parser.add_argument('--limit',type=int,default=200)
    parser.add_argument('--offset',type=int,default=0)
    parser.add_argument('--fetch',action='store_true',help='Execute one bounded page; otherwise show query only')
    parser.add_argument('--contact',help='Contact for WDQS User-Agent, required with --fetch')
    parser.add_argument('--out',type=Path,help='Candidate JSON under build/ or outside the repository; required with --fetch')
    args=parser.parse_args(); _,questions=load()
    questions={q['id']:q for q in questions if q['rule']['kind']=='wikidata-direct'}
    if args.list:
        print('\n'.join(f'{qid}  {q["prompt"]}' for qid,q in questions.items()));return
    if args.question not in questions:parser.error('Choose --question from --list')
    p=plan(questions[args.question],args.limit,args.offset)
    if not args.fetch:print(json.dumps(p,indent=2));return
    if not args.contact or not args.out:parser.error('--fetch requires --contact and --out')
    request=Request('https://query.wikidata.org/sparql?'+urlencode({'query':p['query'],'format':'json'}),
                    headers={'Accept':'application/sparql-results+json','User-Agent':'Drifted/1.0 candidate review ('+args.contact+')'})
    import hashlib
    with urlopen(request,timeout=60) as response:raw=response.read(8*1024*1024+1)
    if len(raw)>8*1024*1024:raise ValueError('Response exceeds size limit')
    rows=parse(p,raw)
    if not rows:raise ValueError('Empty candidate response; check scope or endpoint before continuing')
    root=Path(__file__).resolve().parents[1]
    destination=args.out.resolve()
    if destination.is_relative_to(root) and not destination.is_relative_to(root/'build'):
        parser.error('Inside this repository, write candidate files under the ignored build/ directory')
    snapshot=destination.with_name(destination.name+'.response.json')
    if destination.exists() or snapshot.exists():raise FileExistsError('Candidate or raw response already exists')
    destination.parent.mkdir(parents=True,exist_ok=True)
    with snapshot.open('xb') as stream:stream.write(raw)
    # Exclusive creation: do not overwrite a previous review or source snapshot.
    with destination.open('x',encoding='utf-8') as stream:
        json.dump({'plan':p,'source':{'url':'https://query.wikidata.org/sparql','licence':'CC0-1.0',
                   'sha256':hashlib.sha256(raw).hexdigest(),'snapshot':snapshot.name},'records':rows},stream,indent=2,ensure_ascii=False)
    print(f'{len(rows)} pending candidate records; game catalog unchanged.')

if __name__=='__main__':main()
