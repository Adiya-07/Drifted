"""Phase 13C reviewed memberships, frozen evaluation, and private study selection."""
import hashlib
import random
import unittest
from collections import Counter

from engine import explore_match
from tools.global_coverage import FIXTURE, cases, packed_questions
from tools.global_playtest import WEAK_COHORT, PRIORITY_THEMES, sample_questions


class Phase13CTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.questions = {q['id']: q for q in packed_questions()}

    def test_new_sources_and_prior_diagnostic_repairs(self):
        for suffix, raw, canonical in (
            ('nature-parrot', 'African grey parrot', 'African grey parrot'),
            ('nature-parrot', 'scarlet macaw', 'scarlet macaw'),
            ('nature-cephalopod', 'colossal squid', 'colossal squid'),
            ('nature-cephalopod', 'architeuthis', 'giant squid'),
            ('lifestyle-skirt', 'maxi', 'maxi skirt'),
            ('lifestyle-skirt', 'pleated skirt', 'pleated skirt'),
            ('lifestyle-skirt', 'pencil skirt', 'pencil skirt'),
            ('lifestyle-brush', 'paint brush', 'paintbrush'),
            ('lifestyle-clock', 'atomic clock', 'atomic clock'),
            ('gaming-gaming-platform-nes', 'The Legend of Zelda', 'The Legend of Zelda'),
            ('gaming-platforms', 'Mega Drive', 'Sega Genesis'),
            ('cinema-cinema-language-japanese', 'My Neighbor Totoro', 'My Neighbor Totoro'),
            ('cinema-cinema-language-japanese', 'Spirited Away', 'Spirited Away'),
            ('science-chemistry', 'analytical chemistry', 'analytical chemistry'),
            ('science-telescope', 'space telescope', 'space telescope'),
            ('sports-sports-table-tennis', 'Fan Zhendong', 'Fan Zhendong'),
        ):
            with self.subTest(suffix=suffix, raw=raw):
                q = self.questions['global12-' + suffix]
                result = explore_match.ExploreMatcher(q).validate(q['id'], raw)
                self.assertEqual(result['status'], 'accepted')
                self.assertEqual(result['answer']['name'], canonical)
                row = next(a for a in q['answers'] if a['id'] == result['answer']['id'])
                if raw == 'paint brush':
                    # Reviewed spelling expansion of an existing pinned WordNet identity.
                    self.assertIn('phase12-wordnet', row['source_ids'])
                else:
                    self.assertTrue(any(s.startswith('quality13c-') for s in row['source_ids']))

    def test_invalid_memberships_removed(self):
        for suffix, raw in (
            ('lifestyle-floor-covering', 'flying carpet'),
            ('lifestyle-screw', 'bolt'),
            ('lifestyle-saw', 'pruner'),
            ('lifestyle-cosmetic', 'pencil'),
            ('food-chocolate', 'cocoa butter'),
            ('food-poultry', 'spatchcock'),
            ('nature-ape', 'silverback'),
            ('nature-bee', 'drone'),
        ):
            with self.subTest(suffix=suffix, raw=raw):
                q = self.questions['global12-' + suffix]
                self.assertNotEqual(explore_match.ExploreMatcher(q).validate(q['id'], raw)['status'], 'accepted')

    def test_frozen_fixture_is_disjoint(self):
        path = FIXTURE.with_name('global_phase13c_holdout.json')
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         '4a28b992d77086369f75817a063d73bc365439a4712a59dbe003fcfc8509d21d')
        probes = list(cases(path))
        ids = {qid for qid, _, _ in probes}
        self.assertEqual(len(probes), 310)
        self.assertEqual(len(ids), 31)
        self.assertEqual(sum(bool(expected) for _, _, expected in probes), 155)
        old = {qid for name in ('global_content_holdout.json', 'global_content_fresh.json',
                                'global_phase13_diagnostic.json', 'global_phase13_fresh.json',
                                'global_phase13b_holdout.json')
               for qid, _, _ in cases(FIXTURE.with_name(name))}
        self.assertFalse(ids & old)
        self.assertEqual(len({self.questions[q]['category'] for q in ids}), 12)

    def test_weak_cohort_and_balanced_priority_selection(self):
        self.assertEqual(len(WEAK_COHORT), 28)
        weak = sample_questions(self.questions, 'weak', 50, random.Random(1))
        self.assertEqual(set(weak), WEAK_COHORT)
        self.assertTrue(all(self.questions[q]['version'] > 1 for q in weak))
        priority = sample_questions(self.questions, 'priority', 12, random.Random(1))
        counts = Counter(q['category'] for q in priority.values())
        self.assertEqual(set(counts), PRIORITY_THEMES)
        self.assertEqual(set(counts.values()), {3})
        self.assertEqual(len(priority), 12)
        self.assertNotEqual(set(priority),
                            set(sample_questions(self.questions, 'priority', 12, random.Random(2))))


if __name__ == '__main__':
    unittest.main()
