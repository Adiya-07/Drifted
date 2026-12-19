"""Daily round regression tests; synthetic calibration stays in temporary stores."""
import copy
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from engine import daily, rarity, reviews
from engine.catalog import build_catalog

DATA = Path(__file__).resolve().parents[1]/"data"
NOW = datetime(2026,12,19,12,tzinfo=timezone.utc)
DAY = NOW.astimezone(daily.IST).date()
TN,MANI,RAJA = "district-tn","cinema-mani-ratnam","cinema-ss-rajamouli"
PICK = [TN,MANI,RAJA]
PLAYER = "player001"


class DailyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = build_catalog(DATA)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name)/"daily.sqlite3"
        self.review_db = Path(tmp.name)/"reviews.sqlite3"
        self.catalog = copy.deepcopy(self.base)

    def publish(self, ids=PICK, now=NOW, day=None):
        return daily.publish(self.db,self.catalog,day,ids,now=now)

    def start(self, player=PLAYER, now=NOW):
        return daily.start(self.db,self.catalog,player,now=now)

    def answer(self, pos=1, raw="Coimbatore", player=PLAYER, now=NOW, **kwargs):
        sid = daily.today(self.db,now=now)["challenge_id"]
        return daily.answer(self.db,sid,player,pos,raw,now=now,**kwargs)

    def skip(self,pos,player=PLAYER,now=NOW):
        sid = daily.today(self.db,now=now)["challenge_id"]
        return daily.pass_question(self.db,sid,player,pos,now=now)

    def finish_one(self,now=NOW):
        self.publish([TN],now=now)
        self.start(now=now)
        return self.answer(now=now)["scorecard"]

    def count(self,table):
        with closing(sqlite3.connect(self.db)) as conn:
            return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    def test_ist_boundary_and_aware_clock(self):
        before = datetime(2026,12,19,18,29,59,tzinfo=timezone.utc)
        after = before+timedelta(seconds=1)
        self.assertEqual(daily.today(self.db,now=before)["date"],"2026-12-19")
        self.assertEqual(daily.today(self.db,now=after)["date"],"2026-12-20")
        with self.assertRaises(ValueError):
            daily.today(self.db,now=before.replace(tzinfo=None))

    def test_default_rotation(self):
        ids = daily.default_questions(self.catalog,DAY)
        self.assertEqual(len(set(ids)),3)
        self.assertTrue(ids[0].startswith("district-"))
        self.assertTrue(all(q.startswith("cinema-") for q in ids[1:]))
        self.assertEqual(ids,daily.default_questions(self.catalog,DAY))
        self.assertNotEqual(ids,daily.default_questions(self.catalog,DAY+timedelta(days=1)))

    def test_today_does_not_publish(self):
        self.assertEqual(daily.today(self.db,now=NOW)["status"],"not_published")
        self.assertEqual(self.count("daily_challenges"),0)

    def test_future_schedule_and_no_backdating(self):
        future=NOW+timedelta(days=1)
        p=self.publish(day=DAY+timedelta(days=1))
        self.assertEqual(daily.today(self.db,now=NOW)["status"],"not_published")
        self.assertEqual(daily.today(self.db,now=future)["challenge_id"],p["challenge_id"])
        with self.assertRaises(ValueError):
            self.publish(day=DAY-timedelta(days=1))
        with self.assertRaises(ValueError):
            daily.scorecard(self.db,PLAYER,DAY+timedelta(days=1),now=NOW)

    def test_frozen_publication_is_immutable(self):
        p=self.publish()
        self.assertEqual(p,self.publish())
        with self.assertRaisesRegex(ValueError,"already frozen"):
            self.publish([RAJA,TN])
        self.assertEqual(self.count("daily_challenges"),1)

    def test_atomic_invalid_schedule(self):
        for ids in ([],[TN,TN],[TN,"incorrect"],PICK*2):
            with self.subTest(ids=ids),self.assertRaises(ValueError):
                self.publish(ids)
        self.assertEqual(self.count("daily_challenges"),0)
        self.assertEqual(self.count("rarity_snapshots"),0)

    def test_resume_and_shared_challenge(self):
        a=self.start()
        b=self.start("player002")
        self.assertEqual(a["challenge_id"],b["challenge_id"])
        self.assertEqual(a,self.start())
        self.assertEqual(self.count("daily_rounds"),2)

    def test_active_only_no_answer_list_leak(self):
        self.publish()
        card=self.start()
        self.assertEqual(card["current_question"]["question_id"],TN)
        self.assertEqual(card["resolved"],0)
        self.assertEqual(card["results"],[])
        text=json.dumps(card)
        for forbidden in ("Coimbatore",MANI,RAJA,"snapshot_id","counts","aliases"):
            self.assertNotIn(forbidden,text)

    def test_invalid_and_confirmation_do_not_consume(self):
        self.publish()
        self.start()
        for raw in ("Paris","Coimbator"):
            result=self.answer(raw=raw)
            self.assertEqual(result["submission_status"],"unresolved")
            self.assertEqual(result["scorecard"]["resolved"],0)
        self.assertEqual(self.count("rarity_votes"),0)
        self.assertEqual(self.count("daily_picks"),0)
        self.assertEqual(self.answer()["submission_status"],"accepted")

    def test_out_of_order_and_unstarted(self):
        self.publish()
        with self.assertRaises(ValueError):
            self.answer()
        self.start()
        for pos in (0,2,6,True):
            with self.subTest(pos=pos),self.assertRaises(ValueError):
                self.answer(pos)
        self.assertEqual(self.count("daily_picks"),0)

    def test_retry_canonical_and_no_replacement(self):
        self.publish([RAJA])
        self.start()
        first=self.answer(raw="Eega")
        retry=self.answer(raw="Naan Ee",locale="ml")
        self.assertEqual(retry["submission_status"],"duplicate")
        self.assertEqual(first["scorecard"]["results"][0]["answer"]["id"],retry["scorecard"]["results"][0]["answer"]["id"])
        self.assertEqual(retry["scorecard"]["results"][0]["rarity"]["locale"],"ml")
        self.assertEqual(self.answer(raw="Magadheera")["submission_status"],"already_resolved")
        self.assertEqual(self.count("rarity_votes"),1)

    def test_pass_and_pass_retry(self):
        self.publish()
        self.start()
        self.assertEqual(self.skip(1)["submission_status"],"passed")
        self.assertEqual(self.skip(1)["submission_status"],"duplicate")
        self.assertEqual(self.answer()["submission_status"],"already_resolved")
        self.assertEqual(self.start()["current_question"]["question_id"],MANI)
        self.assertEqual(self.count("rarity_votes"),0)

    def test_cold_scorecard_and_share(self):
        card=self.finish_one()
        self.assertEqual(card["status"],"completed")
        self.assertIsNone(card["total_points"])
        self.assertEqual(card["unranked_accepted"],1)
        self.assertNotIn("current_question",card)
        self.assertNotIn("Coimbatore",card["share_text"])
        self.assertTrue(card["qualifies_for_streak"])

    def test_ranked_and_unranked_mix(self):
        for i in range(100):
            rarity.record(self.db,self.catalog,TN,f"seed{i:05}","Coimbatore")
        self.publish([TN,RAJA])
        first=self.start()
        self.assertEqual(first["ranked_questions"],1)
        result=self.answer(raw="Tiruppur")["scorecard"]
        self.assertEqual(result["total_points"],500)
        result=self.answer(2,"Eega")["scorecard"]
        self.assertEqual(result["total_points"],500)
        self.assertEqual(result["unranked_accepted"],1)
        self.assertEqual(result["results"][0]["rarity"]["sample_size"],100)
        second=self.start("player002")
        self.assertEqual(second["ranked_questions"],1)
        result=self.answer(raw="Tiruppur",player="player002")["scorecard"]
        self.assertEqual(result["results"][0]["rarity"]["count"],0)

    def test_same_question_on_multiple_days(self):
        # A calibration observation already exists, so both freezes reuse it.
        rarity.record(self.db,self.catalog,TN,PLAYER,"Coimbatore")
        self.finish_one()
        next_day=NOW+timedelta(days=1)
        card=self.finish_one(next_day)
        self.assertEqual(card["status"],"completed")
        self.assertEqual(self.count("rarity_snapshots"),1)
        self.assertEqual(self.count("rarity_votes"),1)
        self.assertEqual(self.count("daily_picks"),2)

    def test_stale_challenge_id_and_expired_progress(self):
        old=self.publish()["challenge_id"]
        self.start()
        tomorrow=NOW+timedelta(days=1)
        self.publish(now=tomorrow)
        self.start(now=tomorrow)
        for func,args in ((daily.answer,(self.db,old,PLAYER,1,"Coimbatore")),
                          (daily.pass_question,(self.db,old,PLAYER,1)),
                          (daily.report,(self.db,self.review_db,old,PLAYER,1,"Unknown"))):
            with self.assertRaisesRegex(ValueError,"active challenge"):
                func(*args,now=tomorrow)
        self.assertEqual(self.count("daily_picks"),0)
        card=daily.scorecard(self.db,PLAYER,DAY,now=tomorrow)
        self.assertEqual(card["status"],"expired")
        self.assertNotIn("current_question",card)

    def test_streak_and_grace_day(self):
        self.assertEqual(daily.streak(self.db,PLAYER,now=NOW)["current_streak"],0)
        self.finish_one()
        tomorrow=NOW+timedelta(days=1)
        self.assertEqual(daily.streak(self.db,PLAYER,now=tomorrow)["current_streak"],1)
        self.finish_one(tomorrow)
        self.assertEqual(daily.streak(self.db,PLAYER,now=tomorrow)["current_streak"],2)
        later=NOW+timedelta(days=4)
        self.assertEqual(daily.streak(self.db,PLAYER,now=later)["current_streak"],0)
        self.finish_one(later)
        s=daily.streak(self.db,PLAYER,now=later)
        self.assertEqual((s["current_streak"],s["best_streak"],s["qualifying_days"]),(1,2,3))

    def test_all_pass_no_streak(self):
        self.publish([TN])
        self.start()
        self.assertFalse(self.skip(1)["scorecard"]["qualifies_for_streak"])
        s=daily.streak(self.db,PLAYER,now=NOW)
        self.assertEqual((s["completed_rounds"],s["qualifying_days"]),(1,0))

    def test_incomplete_no_streak(self):
        self.publish()
        self.start()
        self.answer()
        self.assertEqual(daily.streak(self.db,PLAYER,now=NOW)["qualifying_days"],0)

    def test_concurrent_starts(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            cards=list(pool.map(self.start,["player001","player002","player003","player004"]))
        self.assertEqual(len({c["challenge_id"] for c in cards}),1)
        self.assertEqual(self.count("daily_challenges"),1)
        self.assertEqual(self.count("daily_rounds"),4)

    def test_concurrent_answer_retries(self):
        self.publish([TN])
        self.start()
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(lambda _: self.answer(),range(4)))
        self.assertEqual(sorted(r["submission_status"] for r in results),["accepted"]+["duplicate"]*3)
        self.assertEqual(self.count("rarity_votes"),1)
        self.assertEqual(self.count("daily_picks"),1)

    def test_atomic_pick_and_vote_rollback(self):
        self.publish([TN])
        self.start()
        with patch("engine.daily._card",side_effect=RuntimeError("simulated failure")):
            with self.assertRaises(RuntimeError):
                self.answer()
        self.assertEqual(self.count("rarity_votes"),0)
        self.assertEqual(self.count("daily_picks"),0)
        self.assertEqual(self.start()["status"],"in_progress")

    def test_challenge_integrity(self):
        self.publish()
        with closing(sqlite3.connect(self.db)) as conn,conn:
            conn.execute("UPDATE daily_challenges SET payload='{}'")
        with self.assertRaisesRegex(ValueError,"integrity"):
            self.start()

    def test_live_catalog_changes_do_not_change_frozen_match(self):
        self.publish([TN])
        q=next(q for q in self.catalog["questions"] if q["id"]==TN)
        q["answers"]=[a for a in q["answers"] if a["name"]!="Coimbatore"]
        self.start()
        self.assertEqual(self.answer()["submission_status"],"accepted")

    def test_report_frozen_question_without_progress(self):
        self.publish([TN])
        card=self.start()
        result=daily.report(self.db,self.review_db,card["challenge_id"],PLAYER,1,"Unknown district",now=NOW)
        self.assertTrue(result)
        self.assertEqual(self.start()["resolved"],0)
        self.assertEqual(self.count("rarity_votes"),0)
        self.answer()
        with self.assertRaises(ValueError):
            daily.report(self.db,self.review_db,card["challenge_id"],PLAYER,1,"Other",now=NOW)

    def test_cli_unicode_and_complete_round(self):
        env={**os.environ,"PYTHONUTF8":"0","PYTHONIOENCODING":"cp1252"}
        def run(*args):
            return json.loads(subprocess.check_output([sys.executable,"-m","engine","--rarity-db",str(self.db),*args],env=env).decode("utf-8"))
        run("daily-publish","--questions",TN)
        card=run("daily-start",PLAYER)
        card=run("daily-answer",card["challenge_id"],PLAYER,"1","Coimbatore","--locale","ml")["scorecard"]
        self.assertEqual(card["status"],"completed")
        self.assertIn("☕",card["share_text"])
        self.assertEqual(run("daily-streak",PLAYER)["current_streak"],1)

if __name__=="__main__":
    unittest.main()
