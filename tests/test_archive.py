"""Archive replays are free and isolated from the authoritative daily game."""
import tempfile
import unittest
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from engine import archive, daily, rarity, history
from engine.api import create_app
from engine.catalog import build_catalog

DATA = Path(__file__).resolve().parents[1] / "data"
NOW = datetime(2026, 12, 26, 12, tzinfo=timezone.utc)
PLAYER = "archive-player-1"
FRUIT = "casual-fruits"


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(DATA)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = self.root / "game.sqlite3"
        self.clock = NOW

    def count(self, table):
        with closing(sqlite3.connect(self.db)) as con:
            return con.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]

    def published(self, now=NOW-timedelta(days=1)):
        return daily.publish(self.db, self.catalog, question_ids=[FRUIT], now=now)

    def test_original_free_replay_preserves_frozen_score_and_creates_no_observations(self):
        challenge = self.published()
        past = NOW-timedelta(days=1)
        daily.start(self.db, self.catalog, PLAYER, now=past)
        original = daily.answer(self.db, challenge["challenge_id"], PLAYER, 1, "Phalsa", now=past)["scorecard"]
        vote_count = self.count("rarity_votes")
        round_count = self.count("daily_rounds")
        pick_count = self.count("daily_picks")
        plays_count = self.count("rarity_plays")
        stats = history.history(self.db, PLAYER, now=NOW)["stats"]
        first = archive.start(self.db, self.catalog, challenge["date"], now=NOW)
        self.assertEqual(first["source"], "published")
        self.assertEqual(first["challenge_id"], challenge["challenge_id"])
        self.assertEqual(first["questions"][0]["question_id"], FRUIT)
        for _ in range(3):
            r = archive.check(self.db, first["date"], first["challenge_id"], 1, "Phalsa", now=NOW)
            self.assertEqual(r["game_points"], original["game_score"])
            self.assertEqual(r["estimated_rarity"], original["results"][0]["estimated_rarity"])
        r = archive.check(self.db, first["date"], first["challenge_id"], 1, "Mango", now=NOW)
        self.assertEqual(r["match"]["status"], "accepted")
        self.assertEqual(self.count("rarity_votes"), vote_count)
        self.assertEqual(self.count("daily_rounds"), round_count)
        self.assertEqual(self.count("daily_picks"), pick_count)
        self.assertEqual(self.count("rarity_plays"), plays_count)
        self.assertEqual(history.history(self.db, PLAYER, now=NOW)["stats"], stats)

    def test_unpublished_dates_are_frozen_separately_and_labeled(self):
        planned = archive.list_dates(self.db, now=NOW)
        self.assertEqual(planned["dates"][0], {"date":"2026-12-25","source":"planned"})
        self.assertEqual(planned["latest_date"], "2026-12-25")
        self.assertEqual(planned["earliest_date"], "2026-12-01")
        second = archive.list_dates(self.db, before=planned["next_before"], now=NOW)
        dates = [d["date"] for d in planned["dates"]+second["dates"]]
        self.assertEqual(len(dates), 25)
        self.assertEqual(len(set(dates)), 25)
        self.assertIsNone(second["next_before"])
        before = daily.planned_questions(self.db, self.catalog, "2026-12-26")
        one = archive.start(self.db, self.catalog, "2026-12-25", now=NOW)
        self.assertEqual(one["source"], "reconstructed")
        self.assertEqual(len(one["questions"]), 7)
        self.assertEqual(self.count("daily_challenges"), 0)
        self.assertEqual(self.count("archive_reconstructions"), 1)
        self.assertEqual(self.count("rarity_votes"), 0)
        self.assertEqual(daily.planned_questions(self.db, self.catalog, "2026-12-26"), before)
        self.assertEqual(archive.start(self.db, self.catalog, "2026-12-25", now=NOW+timedelta(days=1)), one)
        self.assertEqual(archive.list_dates(self.db, now=NOW)["dates"][0]["source"], "reconstructed")
        self.assertEqual(self.count("archive_reconstructions"), 1)

    def test_date_and_challenge_guards(self):
        first = self.published()
        for day in ("2026-12-26", "2026-12-27"):
            with self.assertRaisesRegex(ValueError, "after a daily closes"):
                archive.start(self.db, self.catalog, day, now=NOW)
            with self.assertRaisesRegex(ValueError, "after a daily closes"):
                archive.check(self.db, day, first["challenge_id"], 1, "Mango", now=NOW)
        with self.assertRaisesRegex(ValueError, "unavailable"):
            archive.start(self.db, self.catalog, "2026-11-30", now=NOW)
        with self.assertRaisesRegex(ValueError, "Open this archive dive first"):
            archive.check(self.db, first["date"], "a"*64, 1, "Mango", now=NOW)
        with self.assertRaisesRegex(ValueError, "outside this challenge"):
            archive.check(self.db, first["date"], first["challenge_id"], 2, "Mango", now=NOW)
        # The historical date becomes playable at IST midnight, not UTC midnight.
        self.assertEqual(archive.list_dates(self.db, now=datetime(2026,12,25,18,29,tzinfo=timezone.utc))["latest_date"],"2026-12-24")
        self.assertEqual(archive.list_dates(self.db, now=datetime(2026,12,25,18,30,tzinfo=timezone.utc))["latest_date"],"2026-12-25")

    def test_api_archive_contract_for_guests_and_no_answer_bank(self):
        self.published()
        with TestClient(create_app(data_dir=DATA,rarity_db=self.db,reviews_db=self.root/"reviews.sqlite3",
                                  sessions_db=self.root/"sessions.sqlite3",clock=lambda:self.clock)) as client:
            self.assertEqual(client.get("/api/v1/archive").status_code,401)
            token=client.post("/api/v1/session").json()["token"]
            auth={"Authorization":"Bearer "+token}
            dates=client.get("/api/v1/archive",headers=auth).json()
            self.assertEqual(dates["dates"][0]["source"],"published")
            opened=client.post("/api/v1/archive/start",headers=auth,json={"date":"2026-12-25"})
            self.assertEqual(opened.status_code,200,opened.text)
            payload=opened.json()
            self.assertNotIn("snapshot_id",opened.text)
            self.assertNotIn("recognition_estimates",opened.text)
            self.assertNotIn("answers",payload["questions"][0])
            body={"date":"2026-12-25","challenge_id":payload["challenge_id"],"position":1,"answer":"mngo"}
            corrected=client.post("/api/v1/archive/check",headers=auth,json=body)
            self.assertEqual(corrected.status_code,200,corrected.text)
            self.assertEqual(corrected.json()["match"]["status"],"confirm")
            body["answer"]="Mango"
            self.assertEqual(client.post("/api/v1/archive/check",headers=auth,json=body).json()["match"]["status"],"accepted")
            self.assertEqual(client.post("/api/v1/archive/report",headers=auth,json=body).status_code,400)
            body["answer"]="not an existing fruit"
            self.assertEqual(client.post("/api/v1/archive/report",headers=auth,json=body).status_code,201)
            self.assertEqual(client.post("/api/v1/archive/start",headers=auth,json={"date":"2026-12-26"}).status_code,409)
            self.assertEqual(client.get("/api/v1/streak",headers=auth).json()["completed_rounds"],0)
            self.assertEqual(self.count("daily_rounds"),0)
            self.assertEqual(self.count("rarity_votes"),0)
