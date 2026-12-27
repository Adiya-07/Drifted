"""Player-reported fabric recognition and reconstructed archive versioning."""
import copy
import csv
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch

from engine import archive, daily, estimates
from engine.catalog import build_catalog, audit
from engine.match import AnswerMatcher

DATA = Path(__file__).resolve().parents[1] / "data"
QID = "p7-fabrics"
NOW = datetime(2026, 12, 27, 12, tzinfo=timezone.utc)
DAY = "2026-12-17"


class FabricReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(DATA)
        cls.matcher = AnswerMatcher(cls.catalog)
        cls.question = next(q for q in cls.catalog["questions"] if q["id"] == QID)
        with (DATA / "candidates/phase72-fabric-reviews.csv").open(encoding="utf-8", newline="") as f:
            cls.ledger = list(csv.DictReader(f))

    def test_reported_answers_and_tiers(self):
        for raw, suffix, tier in [
            ("jute", "jute", "familiar"),
            ("synthetic", "synthetic-fabric", "common"),
            ("mixed", "mixed-fabric", "common"),
            ("burlap", "hessian", "deep_cut"),
            ("viscose", "rayon", "familiar"),
            ("lycra", "spandex", "deep_cut"),
            ("poly cotton", "polycotton", "familiar"),
        ]:
            with self.subTest(raw=raw):
                result = self.matcher.validate(QID, raw)
                self.assertEqual(result["status"], "accepted")
                self.assertEqual(result["answer"]["id"], QID+"-"+suffix)
                self.assertEqual(estimates.for_question(self.question)[result["answer"]["id"]], tier)

    def test_all_reviewed_forms_and_scope(self):
        self.assertEqual(len(self.ledger), 232)
        for row in self.ledger:
            with self.subTest(label=row["label"]):
                self.assertIn(row["source_id"], self.question["source_ids"])
                self.assertEqual(row["evidence_url"], self.catalog["sources"][row["source_id"]]["url"])
                result = self.matcher.validate(QID, row["label"])
                self.assertEqual(result["status"], "accepted")
                self.assertEqual(result["answer"]["id"], row["answer_id"])
                if row["kind"] == "answer":
                    self.assertEqual(estimates.for_question(self.question)[row["answer_id"]], row["estimate_tier"])
        for raw in ["shirt", "red", "shirt fabric", "cloth", "fabric", "plastic bottle", "jute bag"]:
            with self.subTest(raw=raw):
                self.assertNotEqual(self.matcher.validate(QID, raw)["status"], "accepted")
        self.assertEqual(next(q for q in audit(self.catalog)["questions"] if q["id"] == QID)["ambiguous_keys"], {})

    def old_catalog(self):
        older = copy.deepcopy(self.catalog)
        q = next(q for q in older["questions"] if q["id"] == QID)
        q["version"] -= 1
        added = {row["answer_id"] for row in self.ledger if row["kind"] == "answer"}
        q["answers"] = [a for a in q["answers"] if a["id"] not in added]
        # Make the fixture represent the originally published answer labels.
        for a in q["answers"]:
            remove = {row["label"] for row in self.ledger if row["kind"] == "alias" and row["answer_id"] == a["id"]}
            a["aliases"] = [alias for alias in a["aliases"] if alias["text"] not in remove]
        return older

    def test_reconstructed_replay_gets_corrections_without_rewriting_previous_replay(self):
        older = self.old_catalog()
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp)/"game.sqlite3"
            with patch.object(daily, "_planned_questions", return_value=["casual-fruits", QID]):
                first = archive.start(db, older, DAY, now=NOW)
            self.assertEqual(first["source"], "reconstructed")
            for answer in ["jute", "synthetic", "mixed"]:
                self.assertNotEqual(archive.check(db, DAY, first["challenge_id"], 2, answer, now=NOW)["match"]["status"], "accepted")
            revised = archive.start(db, self.catalog, DAY, now=NOW)
            self.assertNotEqual(first["challenge_id"], revised["challenge_id"])
            self.assertEqual(first["questions"][0], revised["questions"][0])
            self.assertEqual([q["question_id"] for q in first["questions"]], [q["question_id"] for q in revised["questions"]])
            for answer in ["jute", "synthetic", "mixed"]:
                self.assertEqual(archive.check(db, DAY, revised["challenge_id"], 2, answer, now=NOW)["match"]["status"], "accepted")
                self.assertNotEqual(archive.check(db, DAY, first["challenge_id"], 2, answer, now=NOW)["match"]["status"], "accepted")
            self.assertEqual(archive.start(db, self.catalog, DAY, now=NOW), revised)
            self.assertEqual(archive.start(db, older, DAY, now=NOW), revised)
            with daily._connect(db) as connection:
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM archive_revisions").fetchone()[0], 1)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM archive_reconstructions").fetchone()[0], 1)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM daily_challenges").fetchone()[0], 0)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM rarity_votes").fetchone()[0], 0)

    def test_published_archives_keep_their_original_matching(self):
        older = self.old_catalog()
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp)/"game.sqlite3"
            original = daily.publish(db, older, question_ids=[QID], now=NOW-timedelta(days=1))
            replay = archive.start(db, self.catalog, original["date"], now=NOW)
            self.assertEqual(replay["source"], "published")
            self.assertEqual(replay["challenge_id"], original["challenge_id"])
            self.assertNotEqual(archive.check(db, original["date"], replay["challenge_id"], 1, "jute", now=NOW)["match"]["status"], "accepted")
