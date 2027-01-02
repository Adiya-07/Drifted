"""The player menu and mixed dives share one small Geography rotation."""
import random
import unittest
from unittest.mock import patch

from engine import casual_geography as geo, practice


class CasualGeographyTests(unittest.TestCase):
    def setUp(self):
        ids = [*geo.PROMPTS, 'geo-rule-density-500', 'geo-rule-flag-symbol-cross',
               'geo-rule-two-of-cn-in-uz', 'challenge-capital-multiword', 'regional-place']
        self.rows = [dict(id=k, category='geography', prompt='Original') for k in ids]
        self.rows.append(dict(id='pizza', category='food', prompt='Name a topping.'))
        self.mapping = {q['id']:'global' for q in self.rows}
        self.mapping['regional-place'] = 'regional'
        self.catalog = dict(questions=self.rows, _explore_matcher=True)

    def test_mixed_and_theme_menu_filter_without_mutating_catalog(self):
        with patch.object(practice, '_available', return_value=self.rows):
            for scope in ('global', None, 'regional'):
                ids = {q['id'] for q in practice._pool_questions(
                    None, self.catalog, None, scope, self.mapping)}
                expected = set() if scope == 'regional' else set(geo.PROMPTS) | {'pizza'}
                if scope != 'global':
                    expected.add('regional-place')
                self.assertEqual(ids, expected)
            # An already reserved Daily question stays unavailable.
            with patch.object(practice, '_available', return_value=self.rows[1:]):
                themes = practice.themes(None, self.catalog, pool='global', pool_mapping=self.mapping)
                self.assertEqual(next(t['question_count'] for t in themes if t['id']=='geography'), 27)
        self.assertFalse(any('practice_prompt' in q for q in self.rows))

    def test_four_dives_and_requested_prompts(self):
        self.assertTrue({'geo-rule-flag-count-3', 'geo-rule-flag-symbol-star',
                         'geo-rule-currency-shared-names'} <= geo.PROMPTS.keys())
        with patch.object(practice, '_available', return_value=self.rows):
            for seed in range(50):
                seen = {}
                rng = random.Random(seed)
                available = practice._pool_questions(None, self.catalog, None, 'global', self.mapping)
                geography = [q for q in available if practice.theme_for(q)=='geography']
                for dive in range(1, 5):
                    ids = practice.rotating_questions(geography, mixed=False, seen=seen, rng=rng)
                    self.assertFalse(seen.keys() & set(ids))
                    self.assertEqual(len({geo.FAMILIES[key] for key in ids}), 7)
                    seen.update(dict.fromkeys(ids, dive))
                self.assertEqual(seen.keys(), geo.PROMPTS.keys())
            offered = practice.prompts(None, self.catalog, pool='global', theme='geography',
                                       pool_mapping=self.mapping, rotation=lambda pick: pick({}))
            for row in offered:
                self.assertEqual(row['prompt'], geo.PROMPTS[row['question_id']])
