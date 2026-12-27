"""Regression coverage for reported regional wording, including scoped shorthand."""
import copy
import csv
import tempfile
import unittest
from pathlib import Path

from engine.catalog import build_catalog, normalize, audit
from engine.estimates import for_question
from engine.match import AnswerMatcher
from engine import rarity

ROOT = Path(__file__).resolve().parents[1]
PULSES = "p4-pulses"
PAYASAM = "p42-south-payasam"


class PlaytestAliasesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(ROOT / "data")
        cls.questions = {q["id"]: q for q in cls.catalog["questions"]}
        cls.matcher = AnswerMatcher(cls.catalog)
        with (ROOT / "data/candidates/phase71-playtest-reviews.csv").open(encoding="utf-8", newline="") as f:
            cls.rows = list(csv.DictReader(f))

    def test_exact_reported_inputs_and_other_language_forms(self):
        cases = [
            (PULSES, "kollu parupu", "horse-gram"),
            (PULSES, "Kollu paruppu", "horse-gram"),
            (PULSES, "Ulavalu", "horse-gram"),
            (PULSES, "Hurali", "horse-gram"),
            (PULSES, "Muthira", "horse-gram"),
            (PULSES, "paasi parupu", "moong-dal"),
            (PULSES, "Pachai payaru", "green-gram"),
            (PULSES, "Kadalai paruppu", "chana-dal"),
            (PULSES, "Ulutham paruppu", "urad-dal"),
            (PAYASAM, "paasi parupu", "parippu-payasam"),
            (PAYASAM, "paasi paruppu payasam", "parippu-payasam"),
            (PAYASAM, "Moong dal payasam", "parippu-payasam"),
            (PAYASAM, "Hesaru bele", "parippu-payasam"),
            (PAYASAM, "Pesara pappu", "parippu-payasam"),
            (PAYASAM, "Kadalai paruppu", "chana-dal-payasam"),
            (PAYASAM, "javvarisi", "sago-payasam"),
            (PAYASAM, "semiya", "semiya-payasam"),
        ]
        for qid, label, suffix in cases:
            with self.subTest(qid=qid, label=label):
                result = self.matcher.validate(qid, label)
                self.assertEqual(result["status"], "accepted")
                self.assertEqual(result["answer"]["id"], qid+"-"+suffix)

    def test_ledger_entries_are_exact_and_source_scoped(self):
        self.assertEqual(len(self.rows), 147)
        seen = set()
        for row in self.rows:
            qid = row["question_id"]
            with self.subTest(question=qid, label=row["label"]):
                q = self.questions[qid]
                key = (qid, normalize(row["label"]))
                self.assertNotIn(key, seen)
                seen.add(key)
                self.assertIn(row["source_id"], q["source_ids"])
                self.assertEqual(row["evidence_url"], self.catalog["sources"][row["source_id"]]["url"])
                self.assertTrue(row["source_record"])
                result = self.matcher.validate(qid, row["label"])
                self.assertEqual(result["status"], "accepted")
                self.assertEqual(result["answer"]["id"], row["answer_id"])
                if row["kind"] == "answer":
                    self.assertEqual(for_question(q)[row["answer_id"]], row["estimate_tier"])

    def test_no_generic_or_cross_question_acceptance(self):
        for qid, label in [
            (PULSES, "paruppu"), (PULSES, "kollu paruppu payasam"),
            (PAYASAM, "payasam"), (PAYASAM, "payasa"), (PAYASAM, "kollu parupu"),
            (PAYASAM, "kitchen utensil"), (PAYASAM, "sambar"),
        ]:
            with self.subTest(qid=qid, label=label):
                self.assertNotEqual(self.matcher.validate(qid, label)["status"], "accepted")
        for q in audit(self.catalog)["questions"]:
            if q["id"] in {PULSES, PAYASAM}:
                self.assertEqual(q["ambiguous_keys"], {})

    def test_published_snapshot_not_rewritten_by_alias_addition(self):
        older = copy.deepcopy(self.catalog)
        q = next(q for q in older["questions"] if q["id"] == PULSES)
        target = next(a for a in q["answers"] if a["id"] == PULSES+"-horse-gram")
        # Model the pre-fix question without the reported phrase.
        target["aliases"] = [a for a in target["aliases"] if not normalize(a["text"]).startswith("kolluparu")]
        q["version"] -= 1
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp)/"rarity.sqlite3"
            before = rarity.freeze(db, older, PULSES)
            after = rarity.freeze(db, self.catalog, PULSES)
            self.assertNotEqual(before["snapshot_id"], after["snapshot_id"])
            with rarity._connect(db) as connection:
                frozen, _ = rarity._load(connection, before["snapshot_id"])
                fresh, _ = rarity._load(connection, after["snapshot_id"])
            self.assertNotEqual(AnswerMatcher(frozen["catalog"]).validate(PULSES, "kollu parupu")["status"], "accepted")
            self.assertEqual(AnswerMatcher(fresh["catalog"]).validate(PULSES, "kollu parupu")["status"], "accepted")
