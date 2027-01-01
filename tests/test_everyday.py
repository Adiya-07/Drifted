"""Everyday prompts use fixed editorial groups and scoped phrase matching."""
import copy
from collections import Counter
from pathlib import Path
import random
import unittest

from engine import casual_global, estimates, everyday, practice
from engine.explore_match import ExploreMatcher
from tools.global_audit import audit


class EverydayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = dict(questions=[], sources={}, snapshot_date="2027-01-01")
        cls.mapping = {}
        everyday.extend(cls.catalog, cls.mapping)
        cls.by_id = {q['id']: q for q in cls.catalog['questions']}

    def test_global_only_and_balanced_menu(self):
        self.assertFalse(audit(self.catalog, self.mapping)['issues'])
        self.assertEqual(len(self.by_id), 27)
        self.assertEqual(set(self.mapping.values()), {'global'})
        self.assertEqual({q['prompt'] for q in self.by_id.values()},
                         {casual_global.MENU[k][2] for k in self.by_id})
        self.assertTrue(all(q['review_only'] and q['expanded_beta'] for q in self.by_id.values()))
        for theme in practice.THEME_CATEGORIES:
            pool = [dict(id=k, category=t, practice_family=f)
                    for k,(t,f,p) in casual_global.MENU.items() if t==theme]
            seen = {}
            for turn in (1, 2):
                ids = practice.rotating_questions(pool, mixed=False, seen=seen, rng=random.Random(turn))
                self.assertEqual(len(set(ids) - seen.keys()), 7)
                seen.update(dict.fromkeys(ids,turn))
        with self.assertRaises(ValueError):
            everyday.extend(self.catalog, self.mapping)

    def test_all_labels_resolve_to_one_scored_identity(self):
        for key,q in self.by_id.items():
            matcher = ExploreMatcher(q)
            tiers = estimates.for_question(q)
            self.assertEqual(set(tiers), {a['id'] for a in q['answers']})
            self.assertEqual(len(tiers), q['expected_answers'])
            for a in q['answers']:
                self.assertIsNotNone(estimates.receipt(tiers,a['id']))
                for label in [a['name'], *(v['text'] for v in a['aliases'])]:
                    result = matcher.validate(key,label)
                    self.assertEqual(result['status'],'accepted',(key,label))
                    self.assertEqual(result['answer']['id'],a['id'],(key,label))

    def test_casual_guesses(self):
        path = Path(__file__).parent / 'fixtures/everyday_guesses.tsv'
        seen = Counter()
        for line in path.read_text(encoding='utf-8').splitlines():
            key, wrong, *valid = line.split('\t')
            seen[key] += 1
            matcher = ExploreMatcher(self.by_id[key])
            for guess in valid:
                self.assertEqual(matcher.validate(key,guess)['status'],'accepted',(key,guess))
            self.assertNotEqual(matcher.validate(key,wrong)['status'],'accepted')
        self.assertEqual(seen, Counter(self.by_id.keys()))

    def test_prefix_handling_is_bounded_and_local(self):
        q = self.by_id['everyday-school-bag']
        key = q['id']
        matcher = ExploreMatcher(q)
        for bad in ['no pencil','not a pencil','a pencil is missing','my missing pencil','my my pencil',
                    'a ' + ' '*120 + 'pencil','a pencil and an alien']:
            self.assertNotEqual(matcher.validate(key,bad)['status'],'accepted',bad)
        self.assertEqual(matcher.validate(key,'MY pencil')['answer']['id'],
                         matcher.validate(key,'pencils')['answer']['id'])
        other = ExploreMatcher(dict(q, everyday=False))
        self.assertNotEqual(other.validate(key,'my pencil')['status'],'accepted')

    def test_scoped_phrases_keep_identity_and_reject_negations(self):
        for suffix, label, phrases, invalid in [
            ('late', 'missed train', ['I missed my train', 'they missed the train'],
             ["I didn't miss the train", 'no missed train', 'because of nothing']),
            ('late', 'traffic', ['there was a traffic jam', 'because of the traffic', 'due to traffic'],
             ['there was no traffic', 'I avoided the traffic', 'not because of traffic']),
            ('read-spot', 'library', ['at the library', 'in my library', 'inside a library'],
             ['not at the library', 'in a library or car', 'at the the library']),
            ('hear-music', 'concert', ['at a concert', 'at the concert'],
             ['not at a concert', 'in the absence of a concert']),
            ('school-bag', 'pen', ['his pen', 'their pen'],
             ['at the pen', 'due to a pen', 'I was a pen']),
        ]:
            key = 'everyday-' + suffix
            matcher = ExploreMatcher(self.by_id[key])
            target = matcher.validate(key, label)['answer']['id']
            for phrase in phrases:
                with self.subTest(phrase=phrase):
                    self.assertEqual(matcher.validate(key, phrase)['answer']['id'],target)
            for phrase in invalid:
                self.assertNotEqual(matcher.validate(key, phrase)['status'], 'accepted', phrase)

    def test_descriptions_preserve_canonical_answer_and_tier(self):
        cases = {
            "seat": {"a wooden chair": "Chair", "my blue plastic stool": "Stool",
                     "a low wall": "Wall", "a fallen tree": "Log",
                     "a red couch": "Sofa", "an old rocking chair": "Rocking chair",
                     "a black gaming chair": "Office chair"},
            "school-bag": {"crumpled paper": "Paper", "an old bus pass": "Bus pass",
                           "my spare blue pen": "Pen", "a broken pencil": "Pencil",
                           "broken pencil tip": "Broken pencil tip"},
            "bookmark": {"a dried leaf": "Leaf", "a folded train ticket": "Train ticket"},
            "collect": {"cool rocks": "Rock", "old tickets": "Ticket"},
            "hotel": {"extra blankets": "Blanket", "a doorman": "Doorman"},
            "gift": {"a stuffed toy": "Teddy bear", "a gift voucher": "Gift card",
                     "a silver necklace": "Necklace"},
            "festival": {"give sweets": "Give sweets", "eat sweets": "Eat sweets"},
            "concert": {"phone flashlights": "Flashlight", "people dancing": "Dancer"},
            "garden": {"fallen leaves": "Leaf"},
            "reading-material": {"the back of a cereal box": "Cereal box"},
            "play-music": {"an old radio": "Radio"},
            "game-ruin": {"a dead controller": "Broken controller"},
        }
        for topic, phrases in cases.items():
            key = "everyday-" + topic
            question = self.by_id[key]
            matcher = ExploreMatcher(question)
            for raw, target in phrases.items():
                with self.subTest(raw=raw):
                    result = matcher.validate(key, raw)
                    self.assertEqual(result["status"], "accepted")
                    self.assertEqual(result["answer"]["name"], target)
                    original = matcher.validate(key, target)["answer"]["id"]
                    self.assertEqual(result["answer"]["id"], original)
                    self.assertIn(original, estimates.for_question(question))

    def test_descriptions_are_bounded_and_question_specific(self):
        cases = {
            "seat": ["not a wooden chair", "no chair", "red not chair", "wooden chair legs",
                     "a red chair and a sofa", "a photo of a chair", "big red wooden chair",
                     "red red chair", "blue red chair", "a toy chair", "wooden horse",
                     "a tiny fake chair", "old broken chair leg", "chair made of lava"],
            "school-bag": ["a red chair", "not my pen", "blue pen holder", "my missing pencil",
                           "my my blue pencil", "red pen and notebook", "an imaginary pencil"],
            "bookmark": ["a dried tree", "not a dried leaf", "a ticket to nowhere"],
            "hotel": ["wooden chair", "a picture of a towel", "no extra blankets"],
            "gift": ["a gold medal ceremony", "no gift voucher", "fake gift card"],
            "game-ruin": ["working controller", "my controller is not broken"],
        }
        for topic, phrases in cases.items():
            key = "everyday-" + topic
            matcher = ExploreMatcher(self.by_id[key])
            for raw in phrases:
                self.assertNotEqual(matcher.validate(key, raw)["status"], "accepted", raw)
        q = self.by_id["everyday-seat"]
        other = ExploreMatcher(dict(q, everyday=False))
        self.assertNotEqual(other.validate(q["id"], "wooden chair")["status"], "accepted")

    def test_invalid_label_collision_and_stable_ids(self):
        key = 'everyday-seat'
        bank = copy.deepcopy(everyday.banks()[key])
        bank['answers']['common'].reverse()
        rebuilt = everyday.compile_question(key,bank,'2027-01-01')
        self.assertEqual(rebuilt['explore_tiers'],self.by_id[key]['explore_tiers'])
        bank['answers']['rare'].append(['C.H.A.I.R.'])
        with self.assertRaisesRegex(ValueError,'duplicate label'):
            everyday.compile_question(key,bank,'2027-01-01')
