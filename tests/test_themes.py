"""Theme isolation and local operator-only testing on temporary stores."""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from engine import daily, practice, reviews
from engine.api import create_app, PREFIX
from engine.catalog import build_catalog

DATA = Path(__file__).resolve().parents[1] / "data"
NOW = datetime(2026, 12, 27, 12, tzinfo=timezone.utc)
SECRET = "synthetic-test-token-only-123456"
AUTH = {"Authorization": "Bearer " + SECRET}


class ThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(DATA)
        cls.by_id = {q["id"]: q for q in cls.catalog["questions"]}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.game = self.root / "game.sqlite3"
        self.review = self.root / "reviews.sqlite3"

    def client(self, *, enabled=False, peer=("127.0.0.1", 43210), host="127.0.0.1"):
        client = TestClient(create_app(data_dir=DATA, rarity_db=self.game, reviews_db=self.review,
                                       sessions_db=self.root / "sessions.sqlite3", clock=lambda: NOW,
                                       lab_token=SECRET if enabled else ""),
                            base_url="http://" + host, client=peer)
        self.addCleanup(client.close)
        return client

    def counts(self):
        with closing(sqlite3.connect(self.game)) as con:
            return {table: con.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]
                    for table in ("daily_challenges", "daily_rounds", "daily_picks", "rarity_votes", "rarity_snapshots")}

    def test_catalog_theme_partition_and_selection(self):
        self.assertTrue(all(practice.theme_for(q) for q in self.catalog["questions"]))
        # Includes legacy composers without rewriting their stored category.
        self.assertEqual(practice.theme_for(self.by_id["cinema-anirudh-ravichander"]), "music")
        planned = set(daily.planned_questions(self.game, self.catalog, NOW.date().isoformat()))
        cards = practice.themes(self.game, self.catalog, now=NOW)
        self.assertEqual(sum(t["question_count"] for t in cards), len(self.by_id) - len(planned))
        self.assertEqual(len(cards), 9)
        for theme in cards:
            items = practice.prompts(self.game, self.catalog, now=NOW, theme=theme["id"])
            ids = [q["question_id"] for q in items]
            self.assertEqual(len(ids), theme["dive_length"])
            self.assertEqual(len(ids), len(set(ids)))
            self.assertFalse(set(ids) & planned)
            self.assertTrue(all(practice.theme_for(self.by_id[id_]) == theme["id"] for id_ in ids))
            self.assertTrue(all(not q["ranked"] and "answers" not in q for q in items))
        self.assertTrue(all(v == 0 for v in self.counts().values()))

    def test_theme_api_excludes_published_daily_and_does_not_vote(self):
        daily.publish(self.game, self.catalog, question_ids=["casual-fruits", "p5-elements", "p6-human-bones"], now=NOW)
        before = self.counts()
        client = self.client()
        self.assertEqual(client.get(PREFIX + "/practice/themes").status_code, 401)
        guest = {"Authorization": "Bearer " + client.post(PREFIX + "/session").json()["token"]}
        response = client.get(PREFIX + "/practice/themes", headers=guest)
        self.assertEqual(response.status_code, 200)
        science = next(t for t in response.json()["themes"] if t["id"] == "science")
        self.assertEqual(science["dive_length"], 0)
        self.assertEqual(client.get(PREFIX + "/practice/prompts?theme=science", headers=guest).json()["questions"], [])
        response = client.get(PREFIX + "/practice/prompts?theme=food", headers=guest)
        items = response.json()["questions"]
        self.assertEqual(len(items), 7)
        self.assertNotIn("casual-fruits", [q["question_id"] for q in items])
        q = self.by_id[items[0]["question_id"]]
        self.assertEqual(client.post(PREFIX + "/practice/check", headers=guest, json={
            "question_id": q["id"], "answer": q["answers"][0]["name"]}).json()["match"]["status"], "accepted")
        self.assertEqual(client.post(PREFIX + "/practice/check", headers=guest, json={
            "question_id": "casual-fruits", "answer": "Apple"}).status_code, 409)
        self.assertEqual(client.get(PREFIX + "/practice/prompts?theme=unknown", headers=guest).status_code, 400)
        self.assertEqual(before, self.counts())

    def test_lab_disabled_by_default_and_denies_public_peer_or_host(self):
        disabled = self.client()
        self.assertEqual(disabled.get("/lab").status_code, 404)
        self.assertEqual(disabled.get("/lab-assets/lab.mjs").status_code, 404)
        self.assertEqual(disabled.get(PREFIX + "/lab/questions", headers=AUTH).status_code, 404)
        remote = self.client(enabled=True, peer=("192.0.2.1", 1234))
        self.assertEqual(remote.get("/lab").status_code, 404)
        self.assertEqual(remote.get("/lab-assets/lab.mjs").status_code, 404)
        self.assertEqual(remote.get(PREFIX + "/lab/questions", headers=AUTH).status_code, 404)
        foreign_host = self.client(enabled=True, host="example.test")
        self.assertEqual(foreign_host.get(PREFIX + "/lab/questions", headers=AUTH).status_code, 404)

    def test_local_lab_requires_token_checks_and_reports_without_votes(self):
        daily.publish(self.game, self.catalog, question_ids=["casual-fruits"], now=NOW)
        before = self.counts()
        client = self.client(enabled=True)
        self.assertEqual(client.get("/lab").status_code, 200)
        self.assertEqual(client.get("/lab-assets/lab.mjs").status_code, 200)
        self.assertEqual(client.get(PREFIX + "/lab/questions").status_code, 401)
        guest = {"Authorization": "Bearer " + client.post(PREFIX + "/session").json()["token"]}
        self.assertEqual(client.get(PREFIX + "/lab/questions", headers=guest).status_code, 401)
        response = client.get(PREFIX + "/lab/questions", headers=AUTH)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["questions"]), len(self.by_id))
        self.assertNotIn("answers", response.json()["questions"][0])
        check = PREFIX + "/lab/check"
        fruit = {"question_id": "casual-fruits", "answer": "Apple"}
        # Lab deliberately permits today's prompt in the authorized operator context only.
        self.assertEqual(client.post(check, headers=AUTH, json=fruit).json()["match"]["status"], "accepted")
        self.assertEqual(client.post(check, headers=AUTH, json={**fruit, "answer": "aple"}).json()["match"]["status"], "confirm")
        missing = {**fruit, "answer": "not a real fruit qzjx"}
        self.assertEqual(client.post(check, headers=AUTH, json=missing).json()["match"]["status"], "not_found")
        self.assertEqual(client.post(check, headers=AUTH, json={**fruit, "question_id": "not-a-prompt"}).status_code, 404)
        self.assertEqual(client.post(PREFIX + "/lab/report", headers=AUTH, json=fruit).status_code, 400)
        report = client.post(PREFIX + "/lab/report", headers=AUTH, json=missing)
        self.assertEqual(report.status_code, 201)
        self.assertEqual(len(reviews.list_reports(self.review)), 1)
        q = next(q for q in client.get(PREFIX + "/lab/questions", headers=AUTH).json()["questions"] if q["question_id"] == "casual-fruits")
        self.assertEqual(q["pending_reports"], 1)
        self.assertEqual(q["report_occurrences"], 1)
        self.assertEqual(before, self.counts())


if __name__ == "__main__":
    unittest.main()
