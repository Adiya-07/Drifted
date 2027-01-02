"""Direct membership checks, negative controls and invariants over the shared roster."""
from collections import Counter
import unittest

from engine import geography, geo_relations
from engine.catalog import normalize
from engine.explore_match import ExploreMatcher


class GeoRelationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.places = geography.read_tables()
        cls.rules = {r.key:r for r in geography.rules(cls.rows)}
        cls.banks = {k:geography.compile_bank(r, cls.rows, cls.places)
                     for k,r in cls.rules.items()}

    def codes(self, key):
        return {code for code,row in self.rows.items() if self.rules[key].select(row)}

    def test_all_countries_for_three_condition_question(self):
        expected = set('AD AT BY CH HU LI LU MD MK RS SK SM VA'.split())
        key = 'inland-europe-small'
        self.assertEqual(self.codes(key), expected)
        q = dict(id='geo-rule-' + key, answers=self.banks[key])
        matcher = ExploreMatcher(q)
        for code, row in self.rows.items():
            for answer in [row['name'], *row['aliases']]:
                with self.subTest(code=code, answer=answer):
                    self.assertEqual(matcher.validate(q['id'], answer)['status']=='accepted',
                                     code in expected)
        self.assertFalse(self.rules[key].select(dict(region='Europe',coastal=False,population=10_000_000)))

    def test_density_partition_no_rounding(self):
        counts = Counter(code for key,rule in self.rules.items() if rule.family=='density'
                         for code in self.codes(key))
        self.assertEqual(counts, Counter(self.rows.keys()))
        for n in (10,25,50,100,200,500):
            cond = geo_relations.density(n)
            self.assertFalse(cond.test(dict(population=n*100-1,area=100)))
            self.assertTrue(cond.test(dict(population=n*100,area=100)))
        self.assertIn('VA', self.codes('density-500'))
        self.assertIn('AU', self.codes('density-0'))

    def test_reference_sets(self):
        self.assertEqual(self.codes('eu'), set('AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE'.split()))
        self.assertEqual(self.codes('eea') - self.codes('eu'), {'IS','LI','NO'})
        self.assertEqual(self.codes('eu-nato'), self.codes('eu') & self.codes('nato'))
        self.assertEqual(len(self.codes('nato')),32)
        self.assertEqual(self.codes('portuguese-africa'),
                         {k for k,r in self.rows.items() if 'Portuguese' in r.get('official',[])})
        self.assertEqual(self.codes('independence-1960'),set('BJ BF CM CF TD CG CD CI GA MG ML MR NE NG SN SO TG'.split()))
        self.assertEqual(len(self.banks['un-languages']),6)
        self.assertEqual(len(self.banks['eu-languages']),24)
        self.assertEqual(self.codes('money-xcd'),set('AG DM GD KN LC VC'.split()))
        self.assertEqual(self.codes('money-peso'),set('AR CL CO CU DO MX PH UY'.split()))

    def test_location_and_relationships(self):
        for key, yes, no in [
            ('danube','AT','CH'),('mekong','LA','IN'),('alps','MC','ES'),
            ('andes','VE','BR'),('black-sea','GE','GR'),('baltic','SE','NO'),
            ('indian-ocean','MZ','EG'),('atlantic-ocean','ZA','KE'),
            ('flag-asia-blue','IN','JP'),('flag-oceania-red','AU','PW'),
            ('flag-africa-star','ET','KE'),('flag-asia-white','PS','CN'),
            ('point-south','NZ','CA'),('point-east-100','JP','IN'),
            ('point-west-60','US','GB'),('point-equator','KE','IT')]:
            with self.subTest(key=key):
                self.assertIn(yes,self.codes(key))
                self.assertNotIn(no,self.codes(key))
        self.assertIn('Berlin', {a['name'] for a in self.banks['seats-danube']})
        self.assertNotIn('Paris', {a['name'] for a in self.banks['seats-danube']})

    def test_compound_evidence_and_uniqueness(self):
        signatures = set()
        for key, bank in self.banks.items():
            signature = frozenset(normalize(a['name']) for a in bank)
            self.assertNotIn(signature, signatures)
            signatures.add(signature)
            for a in bank:
                self.assertTrue(set(a['source_ids']) <= geography.SOURCES.keys())
        for a in self.banks['eu-nato']:
            self.assertIn('geo-nato-v1',a['source_ids'])
        for a in self.banks['inland-europe-small']:
            self.assertIn('geo-vatican-v1' if a['name']=='Vatican City' else 'geo-population-v1',
                          a['source_ids'])

    def test_euro_roster_and_membership(self):
        area = set('AT BE BG CY DE EE ES FI FR GR HR IE IT LT LU LV MT NL PT SI SK'.split())
        self.assertEqual(self.codes('euro-area'), area)
        self.assertEqual(self.codes('euro-seats'), area | {'AD','MC','ME','SM','VA'})
        self.assertEqual(self.codes('eu-no-euro'), set('CZ DK HU PL RO SE'.split()))
        self.assertIn('EUR', self.rows['ZW']['currencies'])
        self.assertFalse(geo_relations.primary_euro(self.rows['ZW']))

    def test_named_colours_and_bands(self):
        counts = Counter(code for n in range(2, 6) for code in self.codes(f'flag-count-{n}'))
        self.assertEqual(counts, Counter(self.rows.keys()))
        for key, included, excluded in [
            ('flag-count-2', 'JP AT LV QA', 'IN FR'),
            ('flag-count-3', 'BS FR IT DE CY US', 'IN JP ZA'),
            ('flag-count-4', 'IN LK BR', 'DE FR'),
            ('flag-count-5', 'ZA SS', 'IN'),
            ('flag-bands-horizontal', 'IN AT MM PS RS', 'FR TH'),
            ('flag-bands-vertical', 'FR NG IT', 'IN DE'),
            ('flag-only-red-white-blue', 'FR US GB', 'AT IN'),
        ]:
            self.assertTrue(set(included.split()) <= self.codes(key), key)
            self.assertFalse(set(excluded.split()) & self.codes(key), key)

    def test_currency_code_roundtrip_and_aliases(self):
        for key, rule in self.rules.items():
            if rule.output != 'currency':
                continue
            bank = self.banks[key]
            q = dict(id='geo-rule-' + key, answers=bank)
            matcher = ExploreMatcher(q)
            names = {c:n for r in self.rows.values() if rule.select(r)
                     for c,n in r['currencies'].items()}
            if key == "currency-shared-names":
                counts = Counter(c for row in self.rows.values() for c in row["currencies"].keys())
                names = {c:n for c,n in names.items() if counts[c] >= 2}
            self.assertEqual(len(names), len(bank))
            for code, name in names.items():
                a = matcher.validate(q['id'], code.lower())
                self.assertEqual(a['status'], 'accepted', (key, code))
                self.assertEqual(a['answer']['id'], matcher.validate(q['id'], name)['answer']['id'])
        self.assertEqual({a['name'] for a in self.banks['currencies-eu']},
                         {'Euro', 'Czech koruna', 'Danish krone', 'Hungarian forint',
                          'Polish złoty', 'Romanian leu', 'Swedish krona'})

    def test_initial_filters_each_alias_and_each_seat(self):
        initials = [r for r in self.rules.values() if r.initial]
        self.assertEqual(len(initials), 13)
        for rule in initials:
            for answer in self.banks[rule.key]:
                for label in [answer['name'], *(a['text'] for a in answer['aliases'])]:
                    self.assertTrue(label.upper().startswith(rule.initial))
        for key, yes, no in [('b', 'Beijing', 'Peking'), ('p', 'Peking', 'Beijing'),
                             ('s', 'Sucre', 'La Paz'), ('l', 'La Paz', 'Sucre'),
                             ('s', 'San Marino', 'City of San Marino'),
                             ('m', 'Male', 'New Delhi'), ('n', 'New Delhi', 'Delhi')]:
            q = dict(id='geo-rule-seat-start-' + key, answers=self.banks['seat-start-' + key])
            matcher = ExploreMatcher(q)
            self.assertEqual(matcher.validate(q['id'], yes)['status'], 'accepted')
            self.assertNotEqual(matcher.validate(q['id'], no)['status'], 'accepted')

    def test_multi_border_and_currency_projection(self):
        self.assertEqual(self.codes('two-of-cn-in-uz'), set('AF BT KG KZ MM NP PK TJ'.split()))
        self.assertEqual(self.codes('two-of-mz-na-zm'), set('AO BW MW TZ ZA ZM ZW'.split()))
        self.assertEqual(self.codes('next-to-it'), set('AT CH FR SI SM VA'.split()))
        self.assertIn('IN', self.codes('currency-neighbour'))
        self.assertNotIn('JP', self.codes('currency-neighbour'))
        self.assertIn('JP', self.codes('currency-shared'))
        self.assertEqual(len(self.banks['currency-shared-names']), 17)
        for k, row in self.rows.items():
            self.assertEqual(k in self.codes('neighbours-eu'),
                             sum(self.rows[n]['eu'] for n in row['borders']) >= 2)

    def test_snapshot_symbols_and_language_scope(self):
        for key, yes, no in [
            ('flag-symbol-cross','AU','WS'), ('flag-symbol-cross','CH','PG'),
            ('flag-symbol-crescent','TR','JP'), ('flag-symbol-star','US','CA'),
            ('flag-symbol-sun','JP','CN'), ('first-english','JM','MX'),
            ('first-spanish','MX','BR'), ('official-africa-arabic','EG','ZA'),
            ('official-africa-french','SN','KE')]:
            self.assertIn(yes, self.codes(key))
            self.assertNotIn(no, self.codes(key))
        self.assertEqual(self.codes('first-english'), set('AG BB BS BZ CA DM GD GY JM KN LC TT US VC'.split()))
        self.assertEqual(self.codes('first-spanish'), set('AR BO CL CO CR CU DO EC GT HN MX NI PA PE PY SV UY VE'.split()))
        self.assertEqual(self.codes('pacific-americas'), set('CA CL CO CR EC GT HN MX NI PA PE SV US'.split()))
        self.assertEqual(self.codes('pacific-spanish'), self.codes('pacific-americas') - {'US','CA'})
