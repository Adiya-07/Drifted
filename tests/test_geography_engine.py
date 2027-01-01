"""Geography checks use separately stored reference sets and explicit edge cases."""
from collections import Counter
import json
from pathlib import Path
import random
import tempfile
import unittest

from engine import geography as geo, practice
from engine.explore_match import ExploreMatcher
from tools.global_audit import audit
from tools.global_geo_collect import ISO, LANDLOCKED


class GeographyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.countries, cls.places = geo.read_tables()
        cls.catalog = dict(questions=[], sources={}, snapshot_date='2027-01-01')
        cls.mapping = {}
        geo.extend(cls.catalog, cls.mapping)
        cls.q = {q['id'].removeprefix('geo-rule-'): q for q in cls.catalog['questions']}

    def names(self, key):
        return {a['name'] for a in self.q[key]['answers']}

    def test_coverage_and_isolation(self):
        self.assertEqual(set(self.countries), ISO)
        self.assertEqual(set(self.places), ISO)
        self.assertEqual(len(self.q), 265)
        self.assertEqual(set(self.mapping.values()), {'global'})
        self.assertTrue(all(q['review_only'] for q in self.q.values()))
        self.assertFalse(audit(self.catalog, self.mapping)['issues'])
        self.assertEqual(self.names('coast'), {self.countries[k]['name'] for k in ISO - LANDLOCKED})
        self.assertEqual(self.names('next-to-in'), {'China','Pakistan','Nepal','Bangladesh','Bhutan','Myanmar'})
        self.assertEqual(self.names('next-to-de'), {'France','Poland','Netherlands','Luxembourg','Belgium',
                                                  'Denmark','Switzerland','Austria','Czechia'})
        self.assertEqual(self.names('population-0'), {'Andorra','Antigua and Barbuda','Dominica',
                         'Saint Kitts and Nevis','Liechtenstein','Monaco','Marshall Islands','Nauru',
                         'Palau','San Marino','Tuvalu','Vatican City'})

    def test_legacy_cross_check(self):
        # GeoNames snapshots predate the new country table. Explicit differences
        # reflect the chosen border convention, including overseas territories.
        path = geo.ROOT.parents[1] / 'docs/planning/global-geography'
        for key, check, delta in [('four-neighbours', lambda n:n >= 4, {'AL','BW'}),
                                  ('one-neighbour', lambda n:n == 1, {'CU'}),
                                  ('landlocked', None, set())]:
            prior = json.loads((path / (key + '-01.json')).read_bytes())
            codes = {r[0] for r in prior['rows']}
            now = {k for k,r in self.countries.items()
                   if (check(len(r['borders'])) if check else not r['coastal'])}
            self.assertEqual(codes ^ now, delta)

    def test_partitions_and_boundaries(self):
        for family, field in [('population','population'),('area','area')]:
            names = Counter(a['name'] for q in self.q.values() if q['geo_family'] == family
                            for a in q['answers'])
            self.assertEqual(names, Counter(x['name'] for x in self.countries.values()))
            rules = [r for r in geo.rules(self.countries) if r.family == family]
            for i, r in enumerate(rules[1:],1):
                threshold = int(r.key.split('-')[-1])
                self.assertTrue(r.select({field:threshold}))
                self.assertFalse(rules[i-1].select({field:threshold}))
                self.assertTrue(rules[i-1].select({field:threshold-1}))
        self.assertFalse(self.names('borders-3') & self.names('borders-4'))
        self.assertIn('Mexico', self.names('borders-3'))
        self.assertIn('Botswana', self.names('borders-4'))

    def test_matching(self):
        for key, yes, no in [
            ('places-in',['Coimbatore','Kovai','Bangalore','Chennai','Dhaka'],['Colombo','Tokyo']),
            ('capital-asia',['New Delhi','Ulaanbaatar','Kotte','Astana'],['Mumbai','India']),
            ('capital-africa',['Cape Town','Pretoria','Bloemfontein'],['Johannesburg']),
            ('coast',['USA','UK','Japan'],['Switzerland','Kazakhstan']),
            ('population-100000000',['India','United States'],['Singapore']),
            ('borders-4',['Belgium','Thailand'],['Germany','Finland']),
        ]:
            q = self.q[key]
            matcher = ExploreMatcher(q)
            for value in yes + no:
                with self.subTest(key=key,value=value):
                    self.assertEqual(matcher.validate(q['id'],value)['status']=='accepted', value in yes)

    def test_dhaka_is_a_valid_place_in_both_countries(self):
        for key, canonical in [('places-in','Dhāka'),('places-bd','Dhaka')]:
            q = self.q[key]
            match = ExploreMatcher(q).validate(q['id'], 'Dhaka')
            self.assertEqual(match['answer']['name'], canonical)

    def test_homonyms_and_ambiguous_aliases(self):
        rule = geo.Rule('x','test','Test','',lambda _x: True)
        rows = {k:dict(name=name, aliases=aliases) for k,name,aliases in
                [('1','One',['shared','Two']), ('2','Two',['shared']), ('3','One',[])]}
        bank = geo.compile_bank(rule, rows, {})
        self.assertEqual(len(bank),2)
        self.assertFalse(any(a['aliases'] for a in bank))

    def test_rotation_and_snapshot_integrity(self):
        for seed in range(10):
            seen = {}
            rng = random.Random(seed)
            for dive in range(1, 1 + (len(self.q) + 6) // 7):
                ids = practice.rotating_questions(list(self.q.values()), mixed=False, seen=seen, rng=rng)
                self.assertEqual(len(set(ids)),7)
                self.assertEqual(len(set(ids) - seen.keys()),min(7,len(self.q)-len(seen)))
                seen.update(dict.fromkeys(ids,dive))
            self.assertEqual(len(seen),len(self.q))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in geo.HASHES:
                (root / name).write_bytes((geo.ROOT / name).read_bytes())
            for name in geo.HASHES:
                with self.subTest(snapshot=name):
                    path = root / name
                    path.write_text('{}')
                    with self.assertRaises(ValueError):
                        geo.read_tables(root)
                    path.write_bytes((geo.ROOT / name).read_bytes())
