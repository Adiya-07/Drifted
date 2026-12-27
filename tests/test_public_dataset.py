"""Live editorial dataset regressions; source records are provenance, not player votes."""
import csv
from pathlib import Path
import unittest

from engine.catalog import build_catalog, normalize
from engine.match import AnswerMatcher
from engine.estimates import for_question

ROOT = Path(__file__).resolve().parents[1]

class PublicDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(ROOT / "data")
        cls.questions = {q["id"]: q for q in cls.catalog["questions"]}
        cls.matcher = AnswerMatcher(cls.catalog)
        with (ROOT/"data/candidates/phase6-reviewed-public.csv").open(encoding="utf-8", newline="") as f:
            cls.rows = list(csv.DictReader(f))

    def test_every_editorial_decision_is_playable_and_source_registered(self):
        self.assertEqual(len(self.rows), 1440)
        seen = set()
        for row in self.rows:
            with self.subTest(question=row["question_id"], label=row["label"]):
                q = self.questions[row["question_id"]]
                self.assertEqual(row["status"], "editorial_reviewed")
                self.assertIn(row["source_id"], q["source_ids"])
                self.assertIn(row["source_id"], self.catalog["sources"])
                self.assertTrue(row["source_record"])
                self.assertTrue(row["evidence_url"].startswith("https://"))
                key = (q["id"], normalize(row["label"]))
                self.assertNotIn(key, seen)
                seen.add(key)
                result = self.matcher.validate(q["id"], row["label"])
                self.assertEqual(result["status"], "accepted")
                self.assertEqual(result["answer"]["id"], row["answer_id"])
                if row["kind"] == "answer":
                    self.assertEqual(for_question(q)[row["answer_id"]], row["estimate_tier"])
                else:
                    self.assertEqual(row["estimate_tier"], "")

    def test_ordinary_answers_and_regional_aliases_share_canonical_ids(self):
        samples = [
            ("casual-kitchen", "onion cutter", "Vegetable chopper"),
            ("casual-kitchen", "onion chopper", "Vegetable chopper"),
            ("casual-kitchen", "chakli maker", "Chakli maker"),
            ("casual-fruits", "baalehannu", "Banana"),
            ("casual-fruits", "vazhappazham", "Banana"),
            ("casual-fruits", "maambazham", "Mango"),
            ("casual-vegetables", "vankaaya", "Brinjal"),
            ("casual-vegetables", "eerulli", "Onion"),
            ("casual-drinks", "chaaya", "Tea"),
            ("p6-cheeses", "paneer", "Paneer"),
            ("p6-pasta-shapes", "fusilli", "Fusilli"),
            ("p6-jobs", "actress", "Actor"),
            ("p6-sports-equipment", "soccer ball", "Football"),
            ("p6-household-appliances", "washer", "Washing machine"),
            ("p6-human-bones", "kneecap", "Patella"),
            ("p6-toys", "teddy", "Teddy bear"),
        ]
        for qid, label, canonical in samples:
            with self.subTest(qid=qid, label=label):
                answer = self.matcher.validate(qid, label)
                direct = self.matcher.validate(qid, canonical)
                self.assertEqual(answer["status"], "accepted")
                self.assertEqual(answer["answer"]["id"], direct["answer"]["id"])
                self.assertEqual(answer["answer"]["name"], canonical)

    def test_reject_source_mistakes_and_out_of_scope_terms(self):
        samples = [
            ("p4-dairy", "honey"),
            ("p41-india-deities", "kovil"),
            ("p4-breads", "prey"),
            ("p6-toys", "sex toy"),
            ("p6-human-bones", "dog bone"),
            ("p6-pasta-shapes", "tomato sauce"),
            ("p6-jobs", "hobby"),
            ("p6-sports-equipment", "sports stadium"),
            ("p6-cheeses", "cheese pizza"),
            ("p4-hand-tools", "sandblaster"),
        ]
        for qid, label in samples:
            with self.subTest(qid=qid, label=label):
                self.assertNotEqual(self.matcher.validate(qid, label)["status"], "accepted")
