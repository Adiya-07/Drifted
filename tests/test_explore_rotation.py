"""Replay scheduling is guest-specific and cannot change the ranked database."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import random
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from engine import daily, practice
from engine.api import create_app, PREFIX
from engine.catalog import build_catalog
from engine.sessions import GuestStore

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 31, 12, tzinfo=timezone.utc)

def questions(n=50, category="food", prefix="q"):
    return [{"id":f"{prefix}{i}", "category":category} for i in range(n)]


class RotationTests(unittest.TestCase):
    def test_fifty_questions_before_repeat_then_oldest(self):
        available = questions()
        seen = {}
        for dive in range(1, 9):
            ids = practice.rotating_questions(available, mixed=False, seen=seen, rng=random.Random(dive))
            self.assertEqual(len(ids), 7)
            self.assertEqual(len(set(ids)), 7)
            if dive <= 7:
                self.assertFalse(set(ids) & seen.keys())
            else:
                self.assertEqual(len(set(ids) - seen.keys()), 1)
                self.assertTrue(all(seen.get(q,0) in {0,1} for q in ids))
            seen.update(dict.fromkeys(ids,dive))
        self.assertEqual(len(seen), 50)

    def test_challenge_and_parent_no_clash_or_forced_repeat(self):
        available = questions(30)
        available += [{"id":"child","category":"food","parent_questions":["q0","q1"]}]
        seen = {}
        for dive in range(1,5):
            ids=practice.rotating_questions(available,mixed=False,seen=seen,rng=random.Random(dive))
            self.assertEqual(len(ids),7)
            self.assertFalse(set(ids)&seen.keys())
            if "child" in ids:
                self.assertFalse({"q0","q1"}&set(ids))
            seen.update(dict.fromkeys(ids,dive))
        self.assertIn("child",seen)

    def test_mixed_theme_diversity(self):
        available = [q for i,category in enumerate(practice.THEME_CATEGORIES)
                     for q in questions(5,category,str(i)+"-")]
        ids=practice.rotating_questions(available,mixed=True,seen={},rng=random.Random(9))
        self.assertEqual(len({practice.theme_for(q) for q in available if q["id"] in ids}),7)

    def test_persistence_concurrency_guest_isolation_and_revocation(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"sessions.sqlite3"
            store=GuestStore(path)
            first=store.create("peer",0)
            second=store.create("peer",0)
            player=store.authenticate(first)
            other=store.authenticate(second)
            chooser=lambda seen: practice.rotating_questions(questions(),mixed=False,seen=seen,rng=random.Random(5))
            ids=store.rotate_practice(player,chooser)
            def next_round(_):
                return GuestStore(path).rotate_practice(player,chooser)
            with ThreadPoolExecutor(max_workers=4) as pool:
                rounds=list(pool.map(next_round,range(4)))
            self.assertEqual(len(set(ids+sum(rounds,[]))),35)
            self.assertEqual(store.rotate_practice(other,chooser),ids)
            store.revoke(first)
            with sqlite3.connect(path) as conn:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM api_practice_seen WHERE participant=?",(player,)).fetchone()[0],0)
            with self.assertRaises(ValueError):
                store.rotate_practice(player,chooser)

    def test_api_rotation_and_daily_reservation(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            catalog=build_catalog(ROOT/"data")
            game=root/"game.sqlite3"
            daily.publish(game,catalog,question_ids=["casual-fruits"],now=NOW)
            app=create_app(data_dir=ROOT/"data",rarity_db=game,reviews_db=root/"reviews.sqlite3",
                           sessions_db=root/"sessions.sqlite3",clock=lambda:NOW)
            with TestClient(app) as client:
                h={"Authorization":"Bearer "+client.post(PREFIX+"/session").json()["token"]}
                def fetch(theme=None,scope=None):
                    params={k:v for k,v in {"theme":theme,"pool":scope}.items() if v is not None}
                    r=client.get(PREFIX+"/practice/prompts",params=params,headers=h)
                    self.assertEqual(r.status_code,200,r.text)
                    return [q["question_id"] for q in r.json()["questions"]]
                a=fetch("food")
                b=fetch("food")
                self.assertEqual(len(a),7)
                self.assertFalse(set(a)&set(b))
                self.assertNotIn("casual-fruits",a+b)
                # Shared questions carry history between mixed and theme dives.
                c=fetch()
                self.assertFalse(set(a+b)&set(c))
            with sqlite3.connect(game) as conn:
                for name in ("rarity_votes","daily_rounds","daily_picks"):
                    self.assertEqual(conn.execute("SELECT COUNT(*) FROM "+name).fetchone()[0],0)
