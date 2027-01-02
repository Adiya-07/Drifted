"""Pack integrity, isolation and scoped matching for Global Explore."""
from copy import deepcopy
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from engine import estimates, global_expansion as expansion
from engine.catalog import normalize
from engine.explore_match import ExploreMatcher
from tools.global_coverage import FIXTURE, cases


class ExpansionTests(unittest.TestCase):
    def setUp(self):
        self.q = dict(id='global12-nature-bat', prompt='Name a bat.', accepted_scope='Bats',
                      answers=[dict(id='a', name='Fruit bat', aliases=[dict(text='Flying fox', basis='reviewed')],
                                    source_ids=['base'])], expected_answers=1, version=2,
                      explore_tiers={'a':'common'}, source_ids=['base'])
        self.catalog = dict(questions=[self.q], sources={'base':{}})
        self.mapping = {self.q['id']:'shared'}
        self.rows = [['mdd', '1', 'Aba Horseshoe Bat', [], None]]
        self.doc = dict(sources={'mdd':{}}, banks={self.q['id']:dict(
            base=expansion.scope_digest(self.q), rows=self.rows)})

    def apply(self):
        with patch.object(expansion, 'read_pack', return_value=self.doc):
            expansion.apply(self.catalog, self.mapping)

    def test_base_unchanged_and_scores_preserved(self):
        original = deepcopy(self.q)
        self.apply()
        q = self.catalog['questions'][0]
        self.assertEqual(self.q, original)
        self.assertEqual(q['version'], 3)
        self.assertTrue(q['review_only'])
        self.assertEqual(q['expected_answers'], 2)
        self.assertEqual(estimates.for_question(q)['a'], 'common')
        self.assertEqual(ExploreMatcher(q).validate(q['id'], 'Aba Horseshoe Bat')['status'], 'accepted')
        with self.assertRaises(ValueError):
            self.apply()

    def test_conflicts_fail_atomically(self):
        before = deepcopy(self.catalog)
        for bad in [['mdd','2','Flying-fox',[],None], ['mdd','2','New bat',['Fruit Bat'],None],
                    ['missing','3','No source',[],None], ['mdd','1','Again',[],None],
                    ['mdd','4','Wrong identity',['xyz'],'a']]:
            self.rows.append(bad)
            with self.assertRaises(ValueError):
                self.apply()
            self.assertEqual(before, self.catalog)
            self.rows.pop()
        self.q['prompt'] = 'Name another animal.'
        with self.assertRaises(ValueError):
            self.apply()

    def test_real_pack(self):
        pack = expansion.read_pack()
        self.assertEqual(len(pack['banks']), 39)
        def names(qid):
            return {normalize(row[2]) for row in pack['banks'][qid]['rows']}
        self.assertIn('agilegibbon', names('global12-nature-ape'))
        self.assertNotIn('agilegibbon', names('global12-nature-monkey'))
        self.assertNotIn('drone', names('p4-insects'))
        self.assertNotIn('kidneypie', names('global12-food-dessert'))
        self.assertIn('irishsignlanguage', names('global-culture-languages'))
        self.assertNotIn('danishsignlanguagefamily', names('global-culture-languages'))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'tampered'
            p.write_bytes(expansion.PACK.read_bytes()[:-1])
            with self.assertRaises(ValueError):
                expansion.read_pack(p)

    def test_frozen_targeted_fixture(self):
        p = FIXTURE.with_name('global_phase13e_transfer.json')
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),
                         '21353ce9b8cca2070f747cbc97ed1784806ce83e7bf6540a5bebb510fb48ffb5')
        probes = list(cases(p))
        self.assertEqual((len(probes), sum(bool(e) for _,_,e in probes)), (96,60))
