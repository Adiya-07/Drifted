"""Phase 7.8 culture expansion: reviewed identities, scope and Explore gameplay."""
import csv
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient
from engine import daily, estimates, practice
from engine.api import PREFIX, create_app
from engine.catalog import build_catalog, normalize
from engine.match import AnswerMatcher

DATA = Path(__file__).resolve().parents[1] / "data"
NOW = datetime(2026, 12, 28, 12, tzinfo=timezone.utc)
NEW_IDS = {
    "culture-stepwells", "culture-mosques", "culture-churches", "culture-jain-sites",
    "culture-gurdwaras", "culture-textile-printing", "culture-metal-crafts",
    "culture-wood-crafts", "culture-stone-crafts", "culture-theatre", "culture-puppetry",
    "culture-dynasties", "culture-rulers", "culture-scripts", "culture-jewellery",
    "culture-sacred-texts", "culture-martial-arts", "culture-unesco-sites",
}


class CultureExpansionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(DATA)
        cls.questions = {q["id"]: q for q in cls.catalog["questions"]
                         if practice.theme_for(q) == "culture"}
        cls.matcher = AnswerMatcher(cls.catalog)

    def test_review_ledger_and_collision_free_strict_match(self):
        with (DATA / "candidates/phase78-culture-review.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertGreater(len(rows), 1300)
        for row in rows:
            with self.subTest(q=row["question_id"], text=row["text"]):
                q = self.questions[row["question_id"]]
                self.assertIn(row["source_id"], q["source_ids"])
                result = self.matcher.validate(q["id"], row["text"])
                self.assertEqual(result["status"], "accepted")
                self.assertEqual(result["answer"]["id"], row["answer_id"])
                self.assertIn(row["answer_id"], estimates.for_question(q))

    def test_all_new_questions_explore_only(self):
        self.assertEqual(len(self.questions), 40)
        self.assertEqual(len(NEW_IDS), 18)
        self.assertTrue(NEW_IDS <= self.questions.keys())
        for qid in NEW_IDS:
            q = self.questions[qid]
            self.assertIsNone(daily.round_pool(q))
            self.assertEqual(set(estimates.for_question(q)), {a["id"] for a in q["answers"]})

    def test_all_40_questions_through_api(self):
        # Synthetic functional playthrough, never real player evidence.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = root / "game.sqlite3"
            daily.publish(db, self.catalog, question_ids=["casual-fruits"], now=NOW)
            def counts():
                with closing(sqlite3.connect(db)) as con:
                    return tuple(con.execute("SELECT COUNT(*) FROM " + t).fetchone()[0]
                                 for t in ("daily_challenges", "daily_rounds", "daily_picks",
                                           "rarity_votes", "rarity_snapshots"))
            before = counts()
            with TestClient(create_app(data_dir=DATA, rarity_db=db, reviews_db=root / "reviews.sqlite3",
                                       sessions_db=root / "sessions.sqlite3", clock=lambda: NOW)) as client:
                guest = {"Authorization": "Bearer " + client.post(PREFIX + "/session").json()["token"]}
                response = client.get(PREFIX + "/practice/themes", headers=guest)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(next(t for t in response.json()["themes"] if t["id"] == "culture")["question_count"], 40)
                # Six groups, each with a new session to mirror separate Explore rounds.
                items = list(self.questions.values())
                for start in range(0, len(items), 7):
                    guest = {"Authorization": "Bearer " + client.post(PREFIX + "/session").json()["token"]}
                    for q in items[start:start + 7]:
                        with self.subTest(q=q["id"]):
                            response = client.post(PREFIX + "/practice/check", headers=guest, json={
                                "question_id": q["id"], "answer": q["answers"][0]["name"]})
                            self.assertEqual(response.status_code, 200, response.text)
                            data = response.json()
                            self.assertEqual(data["match"]["status"], "accepted")
                            self.assertGreater(data["game_points"], 0)
            self.assertEqual(before, counts())
