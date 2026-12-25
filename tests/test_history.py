"""Personal history: only synthetic guest results in temporary stores."""
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from engine import daily, explore, history, rarity, practice
from engine.api import create_app
from engine.catalog import build_catalog

DATA = Path(__file__).resolve().parents[1] / "data"
NOW = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)
FRUIT, TN = "casual-fruits", "district-tn"
PLAYER = "private-player-001"


class HistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(DATA)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = self.root / "game.sqlite3"

    def publish(self, now=NOW, ids=(FRUIT,), policy=daily.DAILY_POLICY):
        return daily.publish(self.db, self.catalog, question_ids=list(ids), now=now, policy=policy)

    def finish(self, now=NOW, raw="Phalsa", player=PLAYER, policy=daily.DAILY_POLICY):
        pub = self.publish(now, policy=policy)
        daily.start(self.db, self.catalog, player, now=now)
        if raw is None:
            result = daily.pass_question(self.db, pub["challenge_id"], player, 1, now=now)
        else:
            result = daily.answer(self.db, pub["challenge_id"], player, 1, raw, now=now)
        return result["scorecard"]

    def read(self, now=NOW, **kwargs):
        return history.history(self.db, PLAYER, now=now, **kwargs)

    def count(self, table):
        with closing(sqlite3.connect(self.db)) as c:
            return c.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]

    def test_new_guest_empty_and_no_game_started(self):
        data = self.read()
        self.assertEqual(data["dives"], [])
        self.assertIsNone(data["stats"]["deepest_depth_m"])
        self.assertEqual(data["stats"]["completed_rounds"], 0)
        self.assertIsNone(data["next_before"])
        self.assertEqual(self.count("daily_rounds"), 0)
        self.assertEqual(self.count("rarity_votes"), 0)

    def test_exploration_after_close_only_and_frozen(self):
        self.finish(raw="Mango")
        with self.assertRaisesRegex(ValueError, "after the daily closes"):
            explore.explore(self.db, PLAYER, "2026-12-25", now=NOW)
        tomorrow = NOW + timedelta(days=1)
        with self.assertRaisesRegex(ValueError, "Completed dive not found"):
            explore.explore(self.db, "other-private-player", "2026-12-25", now=tomorrow)
        before = self.count("rarity_votes")
        data = explore.explore(self.db, PLAYER, "2026-12-25", now=tomorrow)
        q = data["questions"][0]
        self.assertEqual(q["your_answer"], "Mango")
        self.assertEqual(len(q["examples"]), 5)
        self.assertNotIn("Mango", [a["name"] for a in q["examples"]])
        self.assertEqual({a["basis"] for a in q["examples"]}, {"estimate"})
        self.assertEqual(self.count("rarity_votes"), before)
        rarity.record(self.db, self.catalog, FRUIT, "later-player-123", "Phalsa")
        self.assertEqual(data, explore.explore(self.db, PLAYER, "2026-12-25", now=tomorrow))

    def test_history_uses_frozen_reward_not_live_counts(self):
        card = self.finish()
        result = self.read()
        dive = result["dives"][0]
        self.assertEqual(dive["depth_m"], card["game_score"] * 10)
        self.assertEqual(dive["depth_m"], 1000)
        self.assertEqual(result["stats"]["trench_answers"], 1)
        self.assertEqual(result["stats"]["provisional_trench_answers"], 1)
        self.assertEqual(result["stats"]["measured_trench_answers"], 0)
        self.assertEqual(result["stats"]["current_streak"], 1)
        self.assertEqual(result["stats"]["deepest_date"], card["date"])
        # Add real-to-the-fixture observations after publication; no rescore.
        for i in range(110):
            rarity.record(self.db, self.catalog, FRUIT, f"synthetic{i:05}", "Phalsa")
        self.assertEqual(self.read(), result)

    def test_pagination_all_time_stays_same_and_streak_matches_engine(self):
        self.finish()
        self.finish(NOW+timedelta(days=1), raw="Mango")
        self.finish(NOW+timedelta(days=2), raw=None)
        end = NOW+timedelta(days=2)
        first = self.read(end, limit=1)
        second = self.read(end, before=first["next_before"], limit=1)
        third = self.read(end, before=second["next_before"], limit=1)
        self.assertEqual([first["dives"][0]["date"], second["dives"][0]["date"], third["dives"][0]["date"]],
                         ["2026-12-27","2026-12-26","2026-12-25"])
        self.assertEqual(first["stats"], second["stats"])
        self.assertEqual(second["stats"], third["stats"])
        self.assertIsNone(third["next_before"])
        self.assertEqual(first["stats"]["completed_rounds"], 3)
        self.assertEqual(first["stats"]["best_streak"], 2)
        self.assertEqual(first["stats"]["current_streak"], daily.streak(self.db, PLAYER, now=end)["current_streak"])
        self.assertEqual(first["dives"][0]["depth_m"], 0)
        self.assertEqual(first["dives"][0]["slots"], [{"outcome":"passed","tier":None,"basis":"none"}])

    def test_no_active_prompt_no_other_guest_no_practice(self):
        pub = self.publish(ids=(FRUIT,TN))
        daily.start(self.db,self.catalog,PLAYER,now=NOW)
        daily.answer(self.db,pub["challenge_id"],PLAYER,1,"Phalsa",now=NOW)
        other = "different-guest-001"
        daily.start(self.db,self.catalog,other,now=NOW)
        daily.answer(self.db,pub["challenge_id"],other,1,"Mango",now=NOW)
        daily.advance(self.db,pub["challenge_id"],other,2,now=NOW)
        daily.answer(self.db,pub["challenge_id"],other,2,"Coimbatore",now=NOW)
        practice.check_scored(self.db,self.catalog,"casual-sports","Cricket",now=NOW)
        votes = self.count("rarity_votes")
        result = self.read()
        self.assertEqual(result["dives"], [])
        self.assertEqual(result["stats"]["accepted_answers"], 0)
        self.assertEqual(self.count("rarity_votes"), votes)
        self.assertEqual(daily.scorecard(self.db,PLAYER,now=NOW)["phase"],"reveal")
        self.assertEqual(history.history(self.db,other,now=NOW)["stats"]["completed_rounds"], 1)
        # Persist missed timeouts after midnight; no new picks that grant points.
        done=self.read(NOW+timedelta(days=1))
        self.assertEqual(done["dives"][0]["accepted"], 1)
        self.assertEqual(done["dives"][0]["timed_out"], 1)
        self.assertEqual(done["dives"][0]["depth_m"],1000)
        self.assertEqual(self.count("rarity_votes"),votes)
        encoded=json.dumps(done)
        for secret in ("Phalsa","Coimbatore","Mango",PLAYER,other,pub["challenge_id"],"snapshot_id","question_id","participant_key"):
            self.assertNotIn(secret,encoded)

    def test_legacy_unranked_is_not_zero_depth(self):
        self.finish(policy=daily.QUESTION_POLICY)
        result=self.read()
        self.assertEqual(result["dives"][0]["score_kind"],"legacy_unranked")
        self.assertIsNone(result["dives"][0]["depth_m"])
        self.assertIsNone(result["stats"]["deepest_depth_m"])
        self.assertEqual(result["stats"]["scored_rounds"],0)
        self.assertEqual(result["stats"]["completed_rounds"],1)

    def test_measured_and_blended_trench_are_separate(self):
        q = rarity._question(self.catalog,FRUIT)
        common = next(a for a in q["answers"] if a["name"]=="Mango")
        from engine.catalog import question_fingerprint
        stamp=question_fingerprint(self.catalog,q)
        # Test-only counts from synthetic distinct guests, never production.
        rarity.record(self.db,self.catalog,FRUIT,"seed-player","Mango")
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.executemany("INSERT INTO rarity_votes VALUES(?,?,?,?,?,?)",
                             [(FRUIT,stamp,q["version"],f"test-{i}",common["id"],NOW.isoformat()) for i in range(99)])
        card=self.finish()
        self.assertEqual(card["results"][0]["points_basis"],"blended")
        with closing(sqlite3.connect(self.db)) as conn,conn:
            conn.executemany("INSERT INTO rarity_votes VALUES(?,?,?,?,?,?)",
                             [(FRUIT,stamp,q["version"],f"test-{i}",common["id"],NOW.isoformat()) for i in range(99,699)])
        # This participant already cast an observation for Phalsa. A new
        # accepted pick still earns the frozen reward and is a new daily result.
        card=self.finish(NOW+timedelta(days=1))
        self.assertEqual(card["results"][0]["points_basis"],"rarity")
        stats=self.read(NOW+timedelta(days=1))["stats"]
        self.assertEqual((stats["trench_answers"],stats["provisional_trench_answers"],stats["measured_trench_answers"]),(2,1,1))

    def test_http_exploration_lock_and_guest_privacy(self):
        instant = [NOW]
        with TestClient(create_app(data_dir=DATA,rarity_db=self.db,reviews_db=self.root/"reviews.sqlite3",
                                   sessions_db=self.root/"sessions.sqlite3",clock=lambda:instant[0])) as client:
            path = "/api/v1/history/explore?date=2026-12-25"
            self.assertEqual(client.get(path).status_code,401)
            self.publish()
            h={"Authorization":"Bearer "+client.post("/api/v1/session").json()["token"]}
            card=client.post("/api/v1/daily/start",headers=h).json()
            client.post("/api/v1/daily/answer",headers=h,json={"challenge_id":card["challenge_id"],"position":1,"answer":"Mango"})
            self.assertEqual(client.get(path,headers=h).status_code,409)
            instant[0] = NOW+timedelta(days=1)
            r=client.get(path,headers=h)
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.headers["cache-control"],"no-store")
            self.assertEqual(r.json()["questions"][0]["your_answer"],"Mango")
            self.assertNotIn("snapshot_id",r.text)
            other={"Authorization":"Bearer "+client.post("/api/v1/session").json()["token"]}
            self.assertEqual(client.get(path,headers=other).status_code,404)

    def test_http_history_is_guest_isolated_validated_and_no_store(self):
        with TestClient(create_app(data_dir=DATA,rarity_db=self.db,reviews_db=self.root/"reviews.sqlite3",
                                   sessions_db=self.root/"sessions.sqlite3",clock=lambda:NOW)) as client:
            self.assertEqual(client.get("/api/v1/history").status_code,401)
            self.publish()
            token=client.post("/api/v1/session").json()["token"]
            h={"Authorization":"Bearer "+token}
            card=client.post("/api/v1/daily/start",headers=h).json()
            client.post("/api/v1/daily/answer",headers=h,json={"challenge_id":card["challenge_id"],"position":1,"answer":"Phalsa"})
            response=client.get("/api/v1/history?limit=1",headers=h)
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.headers["cache-control"],"no-store")
            self.assertEqual(response.json()["stats"]["completed_rounds"],1)
            self.assertNotIn("Phalsa",response.text)
            other={"Authorization":"Bearer "+client.post("/api/v1/session").json()["token"]}
            self.assertEqual(client.get("/api/v1/history",headers=other).json()["dives"],[])
            for query, code in (("limit=0",422),("limit=31",422),("before=2026-02-30",400),("before=garbage",422)):
                self.assertEqual(client.get("/api/v1/history?"+query,headers=h).status_code,code)
            self.assertEqual(client.delete("/api/v1/session",headers=h).status_code,200)
            self.assertEqual(client.get("/api/v1/history",headers=h).status_code,401)


if __name__ == "__main__":
    unittest.main()
