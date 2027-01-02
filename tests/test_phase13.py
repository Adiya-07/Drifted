import json
import random
import tempfile
import unittest
from pathlib import Path

from engine import explore_match, global_content, practice
from engine.match import AnswerMatcher
from engine.catalog import question_fingerprint
from tools.global_candidate_queries import plan, parse
from tools.global_coverage import cases, evaluate, packed_questions, FIXTURE
from tools.global_playtest import summarize
from tools.global_audit import audit


def question(qid,names):
    return {'id':qid,'prompt':'Name one','category':'gaming','version':1,'source_ids':['test'],
            'answers':[{'id':str(i),'name':name,'aliases':[],'source_ids':['test']} for i,name in enumerate(names)]}


class Phase13Tests(unittest.TestCase):
    def test_numbered_games_keep_exact_matches_and_filter_wrong_sequels(self):
        q=question('global12-gaming-example',['Portal','Portal 2','Street Fighter III','Street Fighter II'])
        m=explore_match.ExploreMatcher(q)
        self.assertEqual(m.validate(q['id'],'Portal 2')['status'],'accepted')
        self.assertEqual(m.validate(q['id'],'Portal 3')['status'],'not_found')
        result=m.validate(q['id'],'Portl 2')
        self.assertEqual(result['status'],'confirm')
        self.assertEqual([a['name'] for a in result['candidates']],['Portal 2'])
        self.assertEqual([a['name'] for a in m.validate(q['id'],'Street Fightr II')['candidates']],['Street Fighter II'])
        self.assertEqual(AnswerMatcher({'questions':[q]}).validate(q['id'],'Portal 3')['status'],'confirm')

    def test_accents_advisory_and_ambiguous(self):
        q=question('x',['Yuzuru Hanyū','Yūzuru Hanyu','Málaga','Paris'])
        m=explore_match.ExploreMatcher(q)
        self.assertEqual(m.validate('x','Yuzuru Hanyū')['status'],'accepted')
        suggestion=m.validate('x','Yuzuru Hanyu')
        self.assertEqual(suggestion['status'],'confirm')
        self.assertEqual(len(suggestion['candidates']),2)
        self.assertEqual(m.validate('x','Malaga')['status'],'confirm')
        self.assertEqual(m.validate('x','París')['status'],'confirm')

    def test_template_proportions_preserve_freshness(self):
        rows=[question(f'global12-sports-sports-type-{i}',['X']) for i in range(35)]
        rows += [question(f'legacy-{i}',['X']) for i in range(15)]
        seen={}
        for day in range(1,8):
            ids=practice.rotating_questions(rows,mixed=False,seen=seen,rng=random.Random(day))
            self.assertFalse(set(ids)&seen.keys())
            templates=sum(x.startswith('global12-sports-sports-') for x in ids)
            self.assertIn(templates,(4,5,6))
            seen.update(dict.fromkeys(ids,day))
        self.assertEqual(len(seen),49)

    def test_all_source_query_plans_and_evidence(self):
        _,qs=global_content.load()
        plans=[plan(q) for q in qs if q['rule']['kind']=='wikidata-direct']
        self.assertGreater(len(plans),150)
        p=next(p for p in plans if p['question_id']=='global12-sports-sports-gymnastics')
        self.assertIn('?actual wdt:P279*',p['query'])
        self.assertIn('?type ?actual',p['query'])
        self.assertIn('ORDER BY DESC(?links)',p['query'])
        sample={'results':{'bindings':[{'item':{'value':'http://www.wikidata.org/entity/Q123'},
            'type':{'value':'http://www.wikidata.org/entity/Q5'}, 'actual':{'value':'http://www.wikidata.org/entity/Q44'},
            'label':{'value':'Candidate'}, 'links':{'value':'12'}}]}}
        records=parse(p,json.dumps(sample));self.assertEqual(records[0]['review'],'pending')
        self.assertEqual(records[0]['actual_claim'],'Q44')

    def test_repaired_and_fresh_cases(self):
        qs=packed_questions()
        repaired=list(cases(FIXTURE.with_name('global_phase13_diagnostic.json')))
        fresh=list(cases(FIXTURE.with_name('global_phase13_fresh.json')))
        self.assertEqual(len(repaired),252);self.assertEqual(len(fresh),144)
        former={qid for filename in ('global_content_holdout.json','global_content_fresh.json','global_phase13_diagnostic.json')
                for qid,_,_ in cases(FIXTURE.with_name(filename))}
        self.assertFalse(former & {qid for qid,_,_ in fresh})
        for probes,minimum in ((repaired,140),(fresh,49)):
            totals=evaluate(qs,probes)['totals']
            self.assertFalse(totals['outcomes'].get('false_accept',0))
            self.assertGreaterEqual(totals['direct_correct']+totals['correct_suggestions'],minimum)

    def test_audit_and_private_playtest(self):
        q=question('q',['Portal']);catalog={'questions':[q],'sources':{'test':{}}}
        result=audit(catalog,{'q':'global'})
        self.assertEqual(result['questions'],1);self.assertEqual(result['themes']['gaming']['small_banks_under_20'],1)
        with tempfile.TemporaryDirectory() as tmp:
            row={'participant':'00000000000000000000000000000001','question_id':'q','raw':'Portal',
                 'fingerprint':question_fingerprint(catalog,q)}
            stale={**row,'fingerprint':'old'}
            Path(tmp,'sample.jsonl').write_text('\n'.join(map(json.dumps,[row,row,stale]))+'\n')
            report=summarize(catalog,{'q':q},Path(tmp))
            self.assertEqual(report['questions']['q']['accepted'],1)
            self.assertEqual(report['participants'],1);self.assertEqual(report['duplicate_rows'],1)
            self.assertEqual(report['stale_rows'],1);self.assertNotIn('Portal',json.dumps(report))
