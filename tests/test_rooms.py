import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from engine.api import create_app, PREFIX
from engine.catalog import build_catalog


class RoomTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        path = Path(temp.name)
        cls.now = datetime(2026, 12, 19, 12, tzinfo=timezone.utc)
        cls.client = TestClient(create_app(rarity_db=path/'game.db', reviews_db=path/'reviews.db',
                                           sessions_db=path/'sessions.db', clock=lambda: cls.now))
        cls.addClassCleanup(cls.client.close)
        cls.players = [{"Authorization":"Bearer "+cls.client.post(PREFIX+"/session").json()["token"]}
                       for _ in range(3)]
        cls.catalog = build_catalog(Path(__file__).resolve().parents[1]/"data")

    def advance(self, seconds):
        type(self).now += timedelta(seconds=seconds)

    def post(self, user, action, status=200, **fields):
        response = self.client.post(PREFIX+"/rooms", headers=self.players[user],
                                    json=dict(code=self.code, action=action, **fields))
        self.assertEqual(response.status_code, status, response.text)
        return response.json()

    def poll(self, user):
        return self.client.get(PREFIX+"/rooms/"+self.code, headers=self.players[user]).json()

    def setUp(self):
        self.code = ""
        self.code = self.post(0, "host", name="Host", pool="global")["code"]
        self.post(1, "join", name="Guest")

    def test_real_scoring_and_private_turns(self):
        self.post(1, "start", 409)
        self.post(2, "join", 409, name="HOST")
        self.assertNotIn("players", self.poll(2))
        view = self.post(0, "start")
        self.post(2, "join", 409, name="Late")
        self.post(0, "skip", 409, turn=view["turn"])
        self.advance(3)
        for i in range(7):
            view = self.poll(0)
            self.assertEqual(view["number"], i+1)
            self.assertEqual(view["prompt"], self.poll(1)["prompt"])
            q = next(q for q in self.catalog["questions"] if q["prompt"]==view["prompt"])
            turn = view["turn"]
            result = self.post(0, "answer", turn=turn, answer=q["answers"][0]["name"])
            self.assertTrue(result["locked"])
            self.post(0, "answer", 409, turn=turn, answer="other")
            self.post(1, "skip", turn=turn)
            for user in [0,1]:
                self.assertEqual(set(self.poll(user)), {"phase","pool","code","host","players","you","colours","mode",
                                 "turn","prompt","number","starts_in","ends_in","count","locked"})
            self.advance(3)
            self.post(1, "skip", 409, turn=turn)
        rows = self.poll(1)["results"]
        self.assertEqual(rows, self.poll(0)["results"])
        self.assertGreater(rows[0]["points"], 0)
        self.assertEqual(rows[0]["depth"], 10*rows[0]["points"])
        self.assertEqual(rows[1]["points"], 0)
        self.post(1, "rematch", 409)
        self.assertEqual(self.post(0, "rematch")["phase"], "lobby")
        self.assertEqual(self.post(0, "start")["number"], 1)

    def test_expiry_transfer_and_timeout(self):
        self.post(0, "leave")
        self.assertTrue(self.poll(1)["host"])
        self.post(1, "start", 409)
        self.post(2, "join", name="New")
        self.post(1, "start")
        self.advance(210)
        self.assertEqual(self.poll(2)["results"][0]["points"], 0)
        self.advance(1800)
        self.assertNotIn("players", self.poll(1))

    def test_departing_host_transfers_without_erasing_results(self):
        view = self.post(0, "start")
        self.advance(3)
        self.post(0, "skip", turn=view["turn"])
        self.post(0, "leave")
        self.assertTrue(self.poll(1)["host"])
        self.assertEqual(self.poll(1)["count"], 0)
        self.advance(210)
        self.assertEqual(len(self.poll(1)["results"]), 2)
        self.assertEqual(self.post(1, "rematch")["players"], ["Guest"])

    def test_pressure_duplicate_shields_and_spectators(self):
        from engine.rooms import Room
        room = Room("ABCDEF", "global", 0, "A", 0, "pressure")
        room.names.update({1:"B",2:"C"})
        room.slots.update({1:1,2:2})
        room.begin([{"prompt":"test"}]*7, 0)
        room.picks = {0:("rare",75),1:("a",50),2:("a",50)}
        room.advance(room.end)
        self.assertEqual(room.lives, {0:3,1:2,2:2})
        self.assertEqual(room.scores, {0:75,1:0,2:0})
        self.assertEqual(room.shields, {0})
        room.advance(room.end)
        self.assertFalse(room.shields)
        self.assertEqual(room.lives[0], 3)
        room.picks = {1:("b",25)}
        room.advance(room.end)
        self.assertEqual(room.active(), {0,1})
        self.assertNotIn("points", room.snapshot(2, room.start))
        room.advance(room.end)
        self.assertEqual(room.snapshot(1, room.end)["results"][0]["name"], "A")

    def test_pressure_timeout_and_colour_stability(self):
        self.code = self.post(0, "host", name="A", mode="pressure")["code"]
        self.post(1, "join", name="B")
        self.post(2, "join", name="C")
        self.post(1, "leave")
        self.assertEqual(self.poll(2)["colours"]["C"], 2)
        view = self.post(0, "start")
        self.assertEqual(view["ends_in"], 25)
        self.advance(69)
        self.assertEqual(self.poll(2)["phase"], "final")
