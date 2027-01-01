"""Global curation is a presentation layer, independent of the review catalog."""
from collections import Counter
import random
from unittest import TestCase
from unittest.mock import patch

from engine import casual_global, practice


class CasualGlobalTests(TestCase):
    def setUp(self):
        self.rows = [dict(id=k, category=t, prompt='Original') for k,(t,_,_) in casual_global.MENU.items()]
        self.rows.extend([
            dict(id='global12-literature-subject-robinsonades', category='literature'),
            dict(id='global12-nature-pinniped', category='nature'),
            dict(id='challenge-job-ending', category='lifestyle', parent_questions=['p6-jobs']),
            dict(id='india-local', category='food'),
        ])
        self.mapping = dict.fromkeys((q['id'] for q in self.rows), 'global')
        self.mapping['india-local'] = 'regional'
        self.mapping['global12-nature-pinniped'] = 'shared'
        self.mapping['p4-birds'] = 'shared'
        next(q for q in self.rows if q['id']=='p4-card-games')['category'] = 'lifestyle'
        self.catalog = dict(questions=self.rows, _explore_matcher=True, _casual_global=True)

    def test_menu_integrity_and_replay(self):
        menu = casual_global.MENU
        self.assertEqual(len(menu), sum(len(g) for groups in casual_global.GROUPS.values()
                                        for g in groups.values()))
        self.assertEqual(set(casual_global.GROUPS), set(practice.THEME_CATEGORIES))
        self.assertEqual(len({p for _,_,p in menu.values()}),len(menu))
        with patch.object(practice, '_available', return_value=self.rows):
            offered = practice._pool_questions(None,self.catalog,None,'global',self.mapping)
            self.assertEqual({q['id'] for q in offered},menu.keys())
            counts = Counter(practice.theme_for(q) for q in offered)
            self.assertEqual(counts,Counter(t for t,_,_ in menu.values()))
            for theme,count in counts.items():
                self.assertGreaterEqual(count,7)
                eligible = [q for q in offered if practice.theme_for(q)==theme]
                for seed in range(10):
                    rng = random.Random(seed)
                    seen = {}
                    for dive in range(1,6):
                        ids = practice.rotating_questions(eligible, mixed=False, seen=seen, rng=rng)
                        self.assertEqual(len(set(ids)),7)
                        self.assertEqual(len(set(ids)-seen.keys()), min(7,count-len(seen)))
                        seen.update(dict.fromkeys(ids,dive))
            self.assertEqual(next(q for q in self.rows if q['id']=='p4-card-games')['category'],'lifestyle')

    def test_regional_isolation_and_default_mix(self):
        with patch.object(practice, '_available', return_value=self.rows):
            regional = practice._pool_questions(None,self.catalog,None,'regional',self.mapping)
            self.assertEqual({q['id'] for q in regional},
                             {'india-local','p4-birds','global12-nature-pinniped'})
            default = practice._pool_questions(None,self.catalog,None,None,self.mapping)
            self.assertEqual({q['id'] for q in default},casual_global.MENU.keys()|{'india-local'})
            for rotation in (None, lambda pick: pick({})):
                rows = practice.prompts(None,self.catalog,pool='global',pool_mapping=self.mapping,
                                        rotation=rotation)
                self.assertEqual(len({q['category'] for q in rows}),7)
                for q in rows:
                    theme,_,text = casual_global.MENU[q['question_id']]
                    self.assertEqual((q['category'], q['prompt']), (theme, text))
