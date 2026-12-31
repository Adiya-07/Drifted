"""Regression checks for reviewed Global corrections; holdout stays separate."""
import hashlib
import unittest

from engine import global_content, explore_match
from tools.global_audit import audit, BOUNDED_SMALL_BANKS
from tools.global_coverage import FIXTURE, cases


class Phase13BTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = {"questions": [], "sources": {}, "snapshot_date": "2026-12-31"}
        global_content.extend(cls.catalog, {})
        cls.questions = {q["id"]: q for q in cls.catalog["questions"]}

    def check_answer(self, suffix, raw, expected):
        q = self.questions["global12-" + suffix]
        match = explore_match.ExploreMatcher(q).validate(q["id"], raw)
        self.assertEqual(match["status"], "accepted", (suffix, raw, match))
        self.assertEqual(match["answer"]["name"], expected)
        return next(a for a in q["answers"] if a["id"] == match["answer"]["id"])

    def test_source_backed_new_coverage(self):
        for suffix, raw, expected in [
            ("food-breakfast", "pancakes", "pancake"),
            ("nature-cephalopod", "vampire squid", "vampire squid"),
            ("nature-ray", "bat ray", "bat ray"),
            ("nature-ant", "Argentine ant", "Argentine ant"),
            ("sports-sports-gymnastics", "Simone Biles", "Simone Biles"),
            ("gaming-gaming-developer-blizzard", "Diablo 2", "Diablo II"),
            ("food-cooking-oil", "rice bran oil", "rice bran oil"),
        ]:
            with self.subTest(suffix=suffix, raw=raw):
                answer = self.check_answer(suffix, raw, expected)
                self.assertTrue(any(s.startswith("quality13b-") for s in answer["source_ids"]))
                for sid in answer["source_ids"]:
                    self.assertIn(sid, self.catalog["sources"])

    def test_same_identity_has_source_and_no_extra_score(self):
        a = self.check_answer("nature-dolphin", "Risso's dolphin", "Risso's dolphin")
        b = self.check_answer("nature-dolphin", "grampus", "Risso's dolphin")
        self.assertEqual(a["id"], b["id"])
        self.assertIn("quality13b-noaa-field-guide", a["source_ids"])
        a = self.check_answer("music-music-cellist", "Pablo Casals", "Pau Casals")
        b = self.check_answer("music-music-cellist", "Pau Casals", "Pau Casals")
        self.assertEqual(a["id"], b["id"])
        self.assertIn("quality13b-casals", a["source_ids"])

    def test_invalid_memberships_not_directly_accepted(self):
        for suffix, raw in [
            ("nature-dolphin", "beluga"),
            ("nature-dolphin", "harbor porpoise"),
            ("nature-dolphin", "vaquita"),
            ("food-cooking-method", "dim sum"),
            ("food-cooking-oil", "drying oil"),
            ("food-pudding", "pease pudding"),
            ("nature-cephalopod", "devilfish"),
        ]:
            with self.subTest(suffix=suffix, raw=raw):
                q = self.questions["global12-" + suffix]
                result = explore_match.ExploreMatcher(q).validate(q["id"], raw)
                self.assertNotEqual(result["status"], "accepted")

    def test_frozen_holdout_not_in_old_fixtures(self):
        path = FIXTURE.with_name("global_phase13b_holdout.json")
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         "b92115574e00ed2b16c01c614c2d0454b712d0d1ca7a27404842a8c4e5d16df1")
        fresh = list(cases(path))
        self.assertEqual(len(fresh), 189)
        old = {qid for name in ("global_content_holdout.json", "global_content_fresh.json",
                                "global_phase13_diagnostic.json", "global_phase13_fresh.json")
               for qid, _, _ in cases(FIXTURE.with_name(name))}
        self.assertFalse(old & {qid for qid, _, _ in fresh})

    def test_bounded_short_banks_not_padding_targets(self):
        qid = sorted(BOUNDED_SMALL_BANKS)[0]
        q = {"id": qid, "category": "geography", "answers": [
            {"id": "valid", "name": "Example", "source_ids": ["s"], "aliases": []}
        ]}
        report = audit({"questions": [q], "sources": {"s": {}}}, {qid: "global"})
        self.assertEqual(report["themes"]["geography"]["small_banks_under_20"], 1)
        self.assertEqual(report["themes"]["geography"]["bounded_small_banks"], [qid])
        self.assertEqual(report["themes"]["geography"]["open_small_bank_questions"], [])
