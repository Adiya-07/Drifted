"""Source-scoped regional additions: maintain identity, snapshots and accepted answers."""
import csv
import unittest
from pathlib import Path

from engine.catalog import build_catalog, normalize, audit
from engine.match import AnswerMatcher
from engine.estimates import for_question

ROOT = Path(__file__).resolve().parents[1]


class RegionalDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(ROOT / "data")
        cls.questions = {q["id"]: q for q in cls.catalog["questions"]}
        cls.matcher = AnswerMatcher(cls.catalog)
        with (ROOT / "data/candidates/phase7-reviewed-public.csv").open(encoding="utf-8", newline="") as f:
            cls.rows = list(csv.DictReader(f))

    def test_source_reviewed_entries_resolve_to_exact_intended_ids(self):
        seen = set()
        for row in self.rows:
            with self.subTest(question=row["question_id"], label=row["label"]):
                q = self.questions[row["question_id"]]
                self.assertEqual(row["status"], "editorial_reviewed")
                self.assertIn(row["source_id"], q["source_ids"])
                self.assertEqual(row["evidence_url"], self.catalog["sources"][row["source_id"]]["url"])
                self.assertTrue(row["source_record"])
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

    def test_regional_and_common_answers_are_accepted_without_guessing(self):
        for q, raw, canonical in [
            ("p41-south-cities", "Virudunagar", "Virudhunagar"),
            ("p41-india-cities", "Sirsilla", "Sircilla"),
            ("p41-south-cities", "Sangareddi", "Sangareddy"),
            ("p41-south-cities", "Kallakurichi", "Kallakkurichchi"),
            ("p41-india-cities", "Ooty", "Ooty"),
            ("casual-fruits", "Danimma", "Pomegranate"),
            ("casual-vegetables", "Kumbalam", "Ash gourd"),
            ("casual-vegetables", "Heerekkai", "Ridge gourd"),
            ("casual-vegetables", "Kappakka", "Cassava"),
            ("casual-spices-herbs", "Arashina", "Turmeric"),
            ("p7-south-crops", "Ragi", "Finger millet"),
            ("p7-cakes", "Black Forest", "Black Forest cake"),
            ("p7-fabrics", "Woollen", "Wool"),
            ("p7-rooms", "Living room", "Living room"),
            ("p7-paper", "Tracing paper", "Tracing paper"),
        ]:
            with self.subTest(q=q, raw=raw):
                result = self.matcher.validate(q, raw)
                self.assertEqual(result["status"], "accepted")
                self.assertEqual(result["answer"]["name"], canonical)

    def test_out_of_scope_and_noisy_source_labels_not_accepted(self):
        for q, raw in [
            ("p7-cakes", "biscuit"), ("p7-rooms", "hotel"),
            ("p7-fabrics", "shirt"), ("p7-paper", "playing card"),
            ("p7-south-crops", "sandwich"), ("p41-south-cities", "Delhi"),
            ("casual-vegetables", "Seemavanga"), ("casual-spices-herbs", "Muthina"),
        ]:
            with self.subTest(q=q, raw=raw):
                self.assertNotEqual(self.matcher.validate(q, raw)["status"], "accepted")

    def test_new_questions_and_changed_city_banks_have_no_ambiguous_keys(self):
        for row in audit(self.catalog)["questions"]:
            if row["id"].startswith("p7-") or row["id"] in {"p41-south-cities", "p41-india-cities"}:
                self.assertEqual(row["ambiguous_keys"], {}, row["id"])
