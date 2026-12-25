"""Diagnostics exercise only synthetic guest activity in temporary databases."""
import copy
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from engine import daily, estimates, playtest, rarity, reviews
from engine.catalog import build_catalog, question_fingerprint
from engine.match import AnswerMatcher

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)
TN = "district-tn"
STATES = "geo-indian-states"
PLAYER = "private-player-123"


class PlaytestAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = build_catalog(ROOT / "data")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.catalog = copy.deepcopy(self.base)
        self.root = Path(tmp.name)
        self.db = self.root / "game # pilot.sqlite3"
        self.reviews = self.root / "feedback.sqlite3"

    def audit(self):
        return playtest.audit(self.catalog, self.db, self.reviews)

    def row(self, result, qid=TN):
        return next(row for row in result["questions"] if row["question_id"] == qid)

    def test_fresh_audit_does_not_create_any_database(self):
        result = self.audit()
        self.assertEqual(result["stores"], {"rarity_present": False, "reviews_present": False})
        self.assertEqual(result["summary"]["ordinary_questions"], 101)
        self.assertEqual(result["summary"]["ordinary_without_trench_option"], 0)
        self.assertEqual(result["summary"]["ordinary_without_observations"], 101)
        self.assertIsNone(self.row(result)["daily"]["acceptance_among_resolved"])
        self.assertEqual(list(self.root.iterdir()), [])

    def test_exact_snapshot_and_deduplicated_votes(self):
        rarity.record(self.db, self.catalog, TN, PLAYER, "Coimbatore")
        rarity.record(self.db, self.catalog, TN, PLAYER, "Coimbatore")
        rarity.record(self.db, self.catalog, TN, PLAYER, "Madurai")
        result = self.audit()
        self.assertEqual(self.row(result)["rarity"]["observations"], 1)
        self.assertEqual(self.row(result)["rarity"]["distinct_answers_observed"], 1)
        self.assertEqual(result["summary"]["current_accepted_observations"], 1)
        question = rarity._question(self.catalog, TN)
        question["version"] += 1
        result = self.audit()
        self.assertEqual(self.row(result)["rarity"]["observations"], 0)
        self.assertEqual(result["summary"]["historical_accepted_observations"], 1)

    def test_review_dedup_privacy_and_stale_scope(self):
        rid = reviews.submit(self.reviews, self.catalog, TN, "Private fake answer",
                             source="https://example.test/review", note="Private note")["report_id"]
        reviews.submit(self.reviews, self.catalog, TN, "Private fake answer")
        result = self.audit()
        self.assertEqual(result["questions"][0]["question_id"], TN)
        report = self.row(result)["reviews"]
        self.assertEqual((report["pending"], report["pending_occurrences"]), (1, 2))
        self.assertEqual(report["pending_not_found"], 1)
        encoded = json.dumps(result)
        for private in (rid, "Private fake answer", "Private note", "https://example.test/review"):
            self.assertNotIn(private, encoded)
        rarity._question(self.catalog, TN)["version"] += 1
        result = self.audit()
        self.assertEqual(self.row(result)["reviews"]["pending"], 0)
        self.assertEqual(result["summary"]["historical_reports"]["pending"], 1)

    def test_explicit_daily_windows_and_midnight(self):
        published = daily.publish(self.db, self.catalog, question_ids=[TN, STATES, "district-kl"], now=NOW)
        challenge = published["challenge_id"]
        day = published["date"]
        for person in (PLAYER, "skip-player-123", "timeout-player-123", "active-player-123"):
            daily.start(self.db, self.catalog, person, now=NOW)
        daily.answer(self.db, challenge, PLAYER, 1, "Coimbatore", now=NOW)
        daily.answer(self.db, challenge, PLAYER, 1, "Coimbatore", now=NOW)
        daily.advance(self.db, challenge, PLAYER, 2, now=NOW)
        daily.pass_question(self.db, challenge, "skip-player-123", 1, now=NOW)
        daily.scorecard(self.db, "timeout-player-123", day, now=NOW+timedelta(days=1))
        # The last two positions of the timed-out round have stored timeout
        # receipts but were never opened. Do not penalize their difficulty.
        result = self.audit()
        row = self.row(result)["daily"]
        self.assertEqual((row["opened"], row["accepted"], row["skipped"],
                          row["timed_out"], row["unresolved"]), (4, 1, 1, 1, 1))
        self.assertEqual(row["acceptance_among_resolved"], 0.3333)
        self.assertEqual(self.row(result, STATES)["daily"]["opened"], 1)
        self.assertEqual(self.row(result, "district-kl")["daily"]["opened"], 0)
        self.assertEqual(result["summary"]["daily_v4_rounds"]["started"], 4)
        self.assertEqual(result["summary"]["daily_v4_rounds"]["completed"], 1)
        self.assertEqual(self.row(result)["rarity"]["observations"], 1)
        for private in (PLAYER, rarity._participant(PLAYER), challenge, "Coimbatore"):
            self.assertNotIn(private, json.dumps(result))
        rarity._question(self.catalog, TN)["version"] += 1
        result = self.audit()
        self.assertEqual(self.row(result)["daily"]["opened"], 0)
        self.assertEqual(result["summary"]["historical_daily_windows"]["opened"], 4)
        self.assertEqual(self.row(result, STATES)["daily"]["opened"], 1)

    def test_older_policy_is_not_misrepresented_as_opened(self):
        daily.publish(self.db, self.catalog, question_ids=[TN], now=NOW, policy=daily.QUESTION_POLICY)
        card = daily.start(self.db, self.catalog, PLAYER, now=NOW)
        daily.answer(self.db, card["challenge_id"], PLAYER, 1, "Coimbatore", now=NOW)
        result = self.audit()
        self.assertEqual(self.row(result)["daily"]["opened"], 0)
        self.assertEqual(self.row(result)["rarity"]["observations"], 1)
        self.assertEqual(result["summary"]["daily_v4_rounds"]["older_policy_started"], 1)

    def test_calibration_availability_uses_live_counts_and_same_reward_policy(self):
        question = rarity._question(self.catalog, STATES)
        tiers = estimates.for_question(question)
        obvious = next(a for a in question["answers"] if tiers[a["id"]] == "common")
        rarity.record(self.db, self.catalog, STATES, PLAYER, obvious["name"])
        stamp = question_fingerprint(self.catalog, question)
        with closing(sqlite3.connect(self.db)) as connection:
            with connection:
                connection.executemany(
                    "INSERT INTO rarity_votes VALUES(?,?,?,?,?,?)",
                    [(STATES, stamp, question["version"], f"synthetic-{i}", obvious["id"],
                      NOW.isoformat()) for i in range(99)])
        row = self.row(self.audit(), STATES)["rarity"]
        self.assertEqual(row["observations"], 100)
        self.assertEqual(row["calibration_stage"], "blending")
        self.assertEqual(row["maximum_game_points"], 100)
        self.assertEqual(row["observations_until_measured"], 600)
        with closing(sqlite3.connect(self.db)) as connection:
            with connection:
                connection.executemany(
                    "INSERT INTO rarity_votes VALUES(?,?,?,?,?,?)",
                    [(STATES, stamp, question["version"], f"synthetic-{i}", obvious["id"],
                      NOW.isoformat()) for i in range(99, 699)])
        row = self.row(self.audit(), STATES)["rarity"]
        self.assertEqual(row["observations"], 700)
        self.assertEqual(row["calibration_stage"], "measured")
        self.assertEqual(row["available_reward_bases"], {"rarity": len(question["answers"])})
        self.assertEqual(row["maximum_game_points"], 100)

    def test_script_coverage_excludes_ambiguous_and_pending_labels(self):
        q = {"id": "synthetic", "answers": [
            {"id": "a", "name": "A", "aliases": [
                {"text": "முறுக்கு", "basis": "reviewed"},
                {"text": "முருக்கு", "basis": "reviewed"},
                {"text": "తెలుగు", "basis": "curated_pending_native_speaker_review"}]},
            {"id": "b", "name": "B", "aliases": [
                {"text": "முறுக்கு", "basis": "reviewed"},
                {"text": "ಕನ್ನಡ", "basis": "reviewed"}]},
        ]}
        matcher = AnswerMatcher({"questions": [q]})
        self.assertEqual(playtest._script_coverage(matcher, "synthetic"),
                         {"ta": 1, "te": 0, "kn": 1, "ml": 0})

    def test_read_only_and_cli_with_windows_legacy_stdout(self):
        rarity.record(self.db, self.catalog, TN, PLAYER, "Coimbatore")
        reviews.submit(self.reviews, self.catalog, TN, "Kovai")
        before = (self.db.read_bytes(), self.reviews.read_bytes())
        result = subprocess.run(
            [sys.executable, "-m", "engine", "--rarity-db", str(self.db),
             "--reviews-db", str(self.reviews), "playtest-audit"],
            cwd=ROOT, env={**os.environ, "PYTHONUTF8": "0", "PYTHONIOENCODING": "cp1252"},
            capture_output=True, check=True)
        self.assertEqual(json.loads(result.stdout.decode("utf-8")), self.audit())
        self.assertEqual((self.db.read_bytes(), self.reviews.read_bytes()), before)
        summary = subprocess.run([sys.executable, "-m", "engine", "--rarity-db", str(self.db),
                                  "--reviews-db", str(self.reviews), "playtest-audit", "--summary-only"],
                                 cwd=ROOT, capture_output=True, check=True)
        self.assertNotIn("questions", json.loads(summary.stdout))

    def test_wrong_database_surfaces_error_without_schema_creation(self):
        with closing(sqlite3.connect(self.db)) as conn:
            with conn:
                conn.execute("CREATE TABLE wrong_table (value TEXT)")
        before = self.db.read_bytes()
        with self.assertRaises(sqlite3.OperationalError):
            self.audit()
        self.assertEqual(self.db.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
