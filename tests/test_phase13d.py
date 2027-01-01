"""Phase 13D source-reviewed regressions and synthetic-only private review tests."""
import copy
import hashlib
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest
import uuid
from collections import Counter

from engine.catalog import question_fingerprint
from engine.explore_match import ExploreMatcher
from tools.global_coverage import FIXTURE, cases, packed_questions
from tools.global_player_review import prepare, evaluate
from tools.global_playtest import RELIABILITY_THEMES, private_path, sample_questions


class Phase13DTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.questions = {q['id']: q for q in packed_questions()}

    def test_reviewed_regressions(self):
        for suffix, raw, expected in (
            ('culture-culture-country-brazil', 'MASP', 'São Paulo Museum of Art'),
            ('culture-culture-country-china', 'Palace Museum', 'Palace Museum'),
            ('culture-culture-country-china', 'Nanjing Museum', 'Nanjing Museum'),
            ('music-music-conductor', 'Gustavo Dudamel', 'Gustavo Dudamel'),
            ('sports-sports-label-snooker', 'Stephen Hendry', 'Stephen Hendry'),
            ('sports-sports-field-hockey', 'Dhyan Chand', 'Dhyan Chand'),
            ('lifestyle-dress', 'cocktail dress', 'cocktail dress'),
            ('lifestyle-dress', 'sheath dress', 'sheath dress'),
            ('lifestyle-bedding', 'duvet', 'duvet'),
            ('lifestyle-writing-tool', 'gel pen', 'gel pen'),
            ('nature-deer', 'chital', 'chital'),
            ('nature-deer', 'elk', 'wapiti'),
            ('gaming-gaming-platform-n64', 'GoldenEye 007', 'GoldenEye 007'),
            ('gaming-gaming-label-real-time-strategy', 'StarCraft', 'StarCraft'),
            ('literature-shelf-american-literature', 'Moby Dick', 'Moby Dick'),
        ):
            with self.subTest(suffix=suffix,raw=raw):
                q = self.questions['global12-' + suffix]
                result = ExploreMatcher(q).validate(q['id'],raw)
                self.assertEqual(result['status'],'accepted')
                self.assertEqual(result['answer']['name'],expected)

    def test_removals(self):
        for suffix, raw in (('nature-deer','fawn'),('nature-deer','musk deer'),
                            ('culture-culture-country-china','A.C. Embassy Hotel')):
            q=self.questions['global12-'+suffix]
            self.assertNotEqual(ExploreMatcher(q).validate(q['id'],raw)['status'],'accepted')

    def test_fixture_unchanged_full_ids_and_disjoint_integrated_fixtures(self):
        p=FIXTURE.with_name('global_phase13d_holdout.json')
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),
                         'c548d8eafe555f38e3ae272314169a3cd113cfa32606b3b1965e4f8063c35c63')
        probes=list(cases(p))
        ids={qid for qid,_,_ in probes}
        self.assertEqual((len(probes),len(ids),sum(bool(e) for _,_,e in probes)),(360,36,180))
        self.assertTrue(any(q.startswith('global-culture-') for q in ids))
        self.assertTrue(any(q.startswith('global-geo-') for q in ids))
        old={qid for name in ('global_content_holdout.json','global_content_fresh.json',
                              'global_phase13_diagnostic.json','global_phase13_fresh.json',
                              'global_phase13b_holdout.json','global_phase13c_holdout.json')
             for qid,_,_ in cases(FIXTURE.with_name(name))}
        self.assertFalse(ids & old)

    def test_study_sampler_and_private_path(self):
        chosen=sample_questions(self.questions,'reliability',12,random.Random(9))
        counts=Counter(q['category'] for q in chosen.values())
        self.assertEqual(set(counts),RELIABILITY_THEMES)
        self.assertEqual(set(counts.values()),{3})
        root=FIXTURE.parents[2]
        with self.assertRaises(ValueError):private_path(root/'tests'/'private.json')
        self.assertEqual(private_path(root/'local-playtests'/'global'),root/'local-playtests'/'global')

    def test_private_blinded_review_synthetic_only(self):
        q=self.questions['global12-lifestyle-dress']
        selected={q['id']:q}
        # Only the question's source metadata is needed for synthetic fingerprints.
        catalog={'sources':{s:{} for s in q['source_ids']}}
        fp=question_fingerprint(catalog,q)
        def row(raw, fingerprint=fp):
            return dict(participant=uuid.uuid4().hex,question_id=q['id'],raw=raw,fingerprint=fingerprint)
        responses=[row('cocktail dress'),row('xyzxyz'),row('sheath dress'),row(''),row('old','stale')]
        responses.append(responses[0])
        with TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/'synthetic.jsonl').write_text('\n'.join(json.dumps(r) for r in responses))
            packet=prepare(catalog,selected,d)
            self.assertEqual(packet['receipt_stats']['reviewable'],3)
            self.assertEqual(packet['receipt_stats']['duplicate'],1)
            self.assertEqual(packet['receipt_stats']['stale'],1)
            self.assertNotIn(responses[0]['participant'],json.dumps(packet))
            self.assertTrue(all('status' not in r for r in packet['rows']))
            with self.assertRaises(ValueError):evaluate(catalog,selected,d,packet)
            packet['reviewer_attests_independent']=True  # synthetic exercise of attestation, not actual evidence
            for r in packet['rows']:
                r['verdict']='invalid' if r['answer']=='xyzxyz' else 'valid'
                r['expected_names']=[] if r['verdict']=='invalid' else [r['answer']]
                r['evidence_url']='https://example.org/synthetic-test'
            result=evaluate(catalog,selected,d,packet)
            self.assertEqual(result['totals']['recognition_pct'],100)
            self.assertEqual(result['totals']['direct_false_accepts'],0)
            self.assertNotIn('cocktail dress',json.dumps(result))
            modified=copy.deepcopy(packet)
            modified['rows'][0]['answer']='tampered'
            with self.assertRaises(ValueError):evaluate(catalog,selected,d,modified)
            modified=copy.deepcopy(packet)
            modified['rows'].pop()
            with self.assertRaises(ValueError):evaluate(catalog,selected,d,modified)
            modified=copy.deepcopy(packet)
            modified['rows'][0]['evidence_url']=''
            with self.assertRaises(ValueError):evaluate(catalog,selected,d,modified)


if __name__=='__main__':
    unittest.main()
