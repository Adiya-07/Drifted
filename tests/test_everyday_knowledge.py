"""Shared descriptions stay inside reviewed prompt memberships."""
from itertools import combinations
from random import Random
from unittest import TestCase

from engine import casual_global, everyday, everyday_knowledge, estimates, explore_priors, practice
from engine.catalog import normalize
from engine.explore_match import ExploreMatcher


class KnowledgeTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.banks = everyday_knowledge.load()
        cls.compiled = {k: everyday.compile_question(k, row, "2027-01-01")
                        for k, row in cls.banks.items()}

    def test_shared_objects_keep_scoped_rarity_and_aliases(self):
        def check(topic, text):
            q = self.compiled["everyday-" + topic]
            m = ExploreMatcher(q).validate(q["id"], text)
            if m["status"] != "accepted":
                return None
            return m["answer"]["name"], estimates.for_question(q)[m["answer"]["id"]]

        self.assertEqual(check("wood", "a wooden chair"), ("Chair", "common"))
        self.assertEqual(check("beat", "wooden chair"), ("Chair", "familiar"))
        self.assertEqual(check("museum", "chairs"), ("Chair", "deep_cut"))
        self.assertEqual(check("wake", "my phone ringing"), ("Phone", "common"))
        self.assertEqual(check("pocket", "my mobile phone"), ("Phone", "common"))
        for topic, text in (("pocket", "phone ringing"), ("glass", "wooden chair"),
                            ("wood", "plastic chair"), ("wood", "no wooden table"),
                            ("paper", "glass bottle"), ("glass", "plastic bottle"),
                            ("beat", "not a plastic bucket"), ("wrap", "not some newspaper"),
                            ("library", "door slamming"), ("sing", "in a fake shower"),
                            ("hideout", "not in a cave"), ("listen", "not singing"),
                            ("treasure", "a picture of gold"), ("wood", "chair made of glass")):
            self.assertIsNone(check(topic, text), (topic, text))

    def test_distinct_bats_and_scoped_materials(self):
        wood = ExploreMatcher(self.compiled["everyday-wood"])
        for raw, expected in (("a baseball bat", "Baseball bat"), ("baseball bats", "Baseball bat"),
                              ("a cricket bat", "Cricket bat"), ("bat", "Cricket bat")):
            self.assertEqual(wood.validate("everyday-wood", raw)["answer"]["name"], expected)
        for key, raw in (("glass", "a plastic bottle"), ("wood", "a plastic bottle"),
                         ("glass", "a gold necklace"), ("castle", "a baseball bat")):
            q = self.compiled["everyday-" + key]
            self.assertNotEqual(ExploreMatcher(q).validate(q["id"], raw)["status"], "accepted")

    def test_invalid_facts_are_rejected(self):
        prompt = dict(key="location", theme="music", family="events", prompt="Where?")
        fact = dict(name="Club", aliases="night club", modifiers="", links="location:rare")
        for change in (dict(links=""), dict(links="bad:rare"), dict(links="location:bad"),
                       dict(links="location:rare location:common"), dict(aliases="wrong=hall"),
                       dict(aliases="CLUB"), dict(modifiers="unknown")):
            with self.assertRaises(ValueError):
                everyday_knowledge.compile_banks([prompt], [{**fact, **change}])
        with self.assertRaises(ValueError):
            everyday_knowledge.compile_banks([prompt], [fact, {**fact, "name":"Nightclub", "aliases":""}])

    def test_no_near_duplicate_banks_and_three_fresh_dives(self):
        sets = {k: {normalize(a["name"]) for a in q["answers"]} for k,q in self.compiled.items()}
        for key, names in sets.items():
            self.assertGreaterEqual(len(names), 50, key)
            self.assertEqual(set(self.compiled[key]["explore_tiers"].values()), set(estimates.POINTS))
        for a, b in combinations(sets, 2):
            self.assertLess(len(sets[a] & sets[b]) / len(sets[a] | sets[b]), .5, (a,b))
        for theme in ("music", "culture", "literature"):
            # Simulate the two music exclusions a Daily reservation can cause.
            pool = [dict(id=k, category=t, practice_family=f) for k,(t,f,_) in casual_global.MENU.items()
                    if t == theme and k not in {"bulk-music-genres", "casual-instruments"}]
            seen = {}
            for turn in range(1, 4):
                ids = practice.rotating_questions(pool, mixed=False, seen=seen, rng=Random(turn))
                self.assertEqual(len(set(ids) - seen.keys()), 7)
                seen.update(dict.fromkeys(ids, turn))

    def test_specialist_estimates_never_use_player_spelling(self):
        tier = explore_priors.expansion_tier
        source = "expand-oewn-noun-animal"
        self.assertEqual(tier("p4-birds", "Cape May warbler", source), "deep_cut")
        self.assertEqual(tier("p4-birds", "barn owl", source), "rare")
        self.assertEqual(tier("p4-birds", "Cape May warbler", "other"), "rare")
        self.assertEqual(tier("p4-insects", "Cape May warbler", source), "rare")
        self.assertEqual(tier("global-culture-languages", "Example", "@global-culture-sign-languages", "common"), "rare")
