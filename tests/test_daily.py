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
from collections import Counter
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from engine import daily, rarity, reviews, practice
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
        return daily.publish(self.db,self.catalog,day,ids,now=now,policy=daily.QUESTION_POLICY)

    def start(self, player=PLAYER, now=NOW):
        return daily.start(self.db,self.catalog,player,now=now,policy=daily.QUESTION_POLICY)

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

    def assert_casual_dive(self, ids, lookup):
        self.assertEqual(len(set(ids)),7)
        questions=[lookup[qid] for qid in ids]
        focus=Counter(daily.rotation_focus(q) for q in questions)
        self.assertEqual(focus["south"],4)
        self.assertEqual(focus["general"]+focus["international"],2)
        self.assertLessEqual(focus["international"],1)
        self.assertEqual(focus["india"],1)
        self.assertTrue(all(daily.round_pool(q) for q in questions))
        self.assertFalse(any(map(daily.specialist_question,questions)))
        categories=Counter(daily.question_category(q) for q in questions)
        self.assertLessEqual(max(categories.values()),2)
        self.assertGreaterEqual(len(categories),4)
        families=[daily.FAMILY[qid] for qid in ids if qid in daily.FAMILY]
        self.assertEqual(len(families),len(set(families)))
        self.assertEqual(daily.rotation_focus(questions[0]),"general")

    def test_default_rotation(self):
        lookup={q["id"]:q for q in self.catalog["questions"]}
        history=[]
        seen=set()
        for offset in range(90):
            day=daily.COMMON_DAILY_START-timedelta(days=90-offset)
            ids=daily.default_questions(self.catalog,day)
            self.assertEqual(ids,daily.default_questions(self.catalog,day))
            self.assert_casual_dive(ids,lookup)
            self.assertLessEqual(len(set(ids) & daily.CHALLENGING),1)
            self.assertFalse(set(ids).intersection(set().union(*map(set,history[-7:]))))
            self.assertEqual(sum(daily.rotation_focus(lookup[q])=="international" for q in ids),
                             int(day.toordinal()%daily.INTERNATIONAL_PERIOD==0))
            seen.update(ids)
            history.append(tuple(ids))
        # Exercise every accessible question; detailed legacy prompts remain
        # explicitly selectable, but no longer intrude into default dives.
        expected={q["id"] for q in lookup.values() if daily.round_pool(q)}
        self.assertEqual(seen,expected)
        self.assertGreater(len(set(history)),80)

    def test_common_daily_cutover(self):
        from engine.pools import load
        mapping=load(DATA,self.catalog)
        old_date=daily.COMMON_DAILY_START-timedelta(days=1)
        self.assertEqual(daily.default_questions(self.catalog,old_date),
            ["p7-fabrics","p42-south-airports","casual-indian-sweets","p41-south-singers",
             "p4-trees","p42-south-forts","food-south-breakfast"])
        history=[]
        for offset in range(90):
            day=daily.COMMON_DAILY_START+timedelta(days=offset)
            ids=daily.default_questions(self.catalog,day)
            self.assertEqual(len(set(ids)),7)
            self.assertTrue(all(mapping[qid] in ("global","shared") for qid in ids))
            self.assertFalse(set(ids)&set().union(*map(set,history[-7:])))
            history.append(ids)
        # Published rounds remain authoritative even if manually curated before cutover.
        instant=datetime(2026,12,29,12,tzinfo=timezone.utc)
        daily.publish(self.db,self.catalog,daily.COMMON_DAILY_START,[TN],now=instant)
        self.assertEqual(daily.planned_questions(self.db,self.catalog,daily.COMMON_DAILY_START),[TN])
        following=daily.COMMON_DAILY_START+timedelta(days=1)
        self.assertTrue(all(mapping[qid] in ("global","shared")
                            for qid in daily.planned_questions(self.db,self.catalog,following)))

    def test_live_rotation_respects_curated_history_and_preview(self):
        day = DAY + timedelta(days=1)
        # Force yesterday's curated round to use today's reference prompts.
        previous = daily.default_questions(self.catalog,day)
        daily.publish(self.db,self.catalog,DAY,previous,now=NOW)
        self.assertEqual(daily.planned_questions(self.db,self.catalog,DAY),previous)
        lookup={q["id"]:q for q in self.catalog["questions"]}
        self.assertEqual(self.count("daily_challenges"),1)
        recent=[set(previous)]
        for offset in range(1,16):
            instant=NOW+timedelta(days=offset)
            day=DAY+timedelta(days=offset)
            planned=daily.planned_questions(self.db,self.catalog,day)
            if day < daily.COMMON_DAILY_START:
                self.assert_casual_dive(planned,lookup)
            else:
                self.assertEqual(len(set(planned)),7)
                self.assertTrue(all(daily.rotation_focus(lookup[qid]) in ("general","international") for qid in planned))
            self.assertFalse(set(planned).intersection(set().union(*recent[-7:])))
            # Preview and practice must not publish; practice excludes the
            # identical set that the atomic daily publication will choose.
            self.assertEqual(self.count("daily_challenges"),offset)
            choices={q["question_id"] for q in practice.prompts(self.db,self.catalog,now=instant)}
            self.assertFalse(choices.intersection(planned))
            self.assertEqual(self.count("daily_challenges"),offset)
            daily.publish(self.db,self.catalog,day,now=instant)
            with daily._connect(self.db) as connection:
                challenge=daily._load_challenge(connection,day)
            self.assertEqual([s["question_id"] for s in challenge["slots"]],planned)
            recent.append(set(planned))

    def test_cooldown_relaxes_for_small_catalog(self):
        tiny={"questions":[q for q in self.catalog["questions"] if daily.round_pool(q)][:3]}
        previous=daily.default_questions(tiny,DAY)
        result=daily.default_questions(tiny,DAY+timedelta(days=1),recent={DAY:previous})
        self.assertEqual(len(set(result)),3)
        self.assertEqual(set(result),set(previous))

    def test_practice_balanced_when_daily_is_excluded(self):
        lookup={q["id"]:q for q in self.catalog["questions"]}
        for offset in range(21):
            today=set(daily.default_questions(self.catalog,DAY+timedelta(days=offset)))
            available=[q for q in lookup.values() if q["id"] not in today]
            for seed in range(25):
                ids=daily.balanced_questions(available,seed)
                self.assertFalse(today.intersection(ids))
                self.assert_casual_dive(ids,lookup)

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
        self.assertEqual(card["status"],"completed")
        self.assertEqual(card["completion_reason"],"timeout")
        self.assertEqual(card["timed_out"],3)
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

    def test_timer_starts_when_player_starts_not_when_published(self):
        self.publish()
        later=NOW+timedelta(hours=1)
        card=self.start(now=later)
        self.assertIsNone(card["duration_seconds"])
        self.assertEqual(card["timer_mode"],"question")
        self.assertEqual(card["question_duration_seconds"],25)
        self.assertEqual(card["remaining_seconds"],25)
        self.assertEqual(datetime.fromisoformat(card["deadline_at"]),later+timedelta(seconds=25))

    def test_resume_never_resets_countdown(self):
        self.publish()
        original=self.start()
        after=NOW+timedelta(seconds=12)
        resumed=self.start(now=after)
        self.assertEqual(resumed["deadline_at"],original["deadline_at"])
        self.assertEqual(resumed["remaining_seconds"],13)
        other=self.start("player002",now=after)
        self.assertEqual(other["remaining_seconds"],25)

    def test_wrong_answer_does_not_pause_clock(self):
        self.publish()
        self.start()
        card=self.answer(raw="Paris",now=NOW+timedelta(seconds=6))["scorecard"]
        self.assertEqual(card["remaining_seconds"],19)
        self.assertEqual(card["resolved"],0)

    def test_accept_just_before_deadline_reject_at_deadline(self):
        self.publish()
        self.start()
        deadline=NOW+timedelta(seconds=25)
        first=self.answer(now=deadline-timedelta(microseconds=1))
        self.assertEqual(first["submission_status"],"accepted")
        self.assertEqual(first["scorecard"]["remaining_seconds"],25)
        next_deadline=datetime.fromisoformat(first["scorecard"]["deadline_at"])
        late=self.answer(2,"Thalapathi",now=next_deadline)
        card=late["scorecard"]
        self.assertEqual(late["submission_status"],"time_expired")
        self.assertEqual(card["status"],"in_progress")
        self.assertEqual(card["current_question"]["position"],3)
        self.assertEqual(card["timed_out"],1)
        self.assertEqual(card["accepted"],1)
        self.assertEqual(card["passed"],0)
        self.assertEqual(card["remaining_seconds"],25)
        self.assertEqual(card["results"][1]["outcome"],"timed_out")
        final=self.start(now=next_deadline+timedelta(seconds=25))
        self.assertEqual(final["completion_reason"],"timeout")
        self.assertEqual(final["timed_out"],2)
        self.assertEqual(final["remaining_seconds"],0)
        self.assertIn("⌛",final["share_text"])
        self.assertEqual(datetime.fromisoformat(final["completed_at"]),next_deadline+timedelta(seconds=25))
        self.assertEqual(self.count("rarity_votes"),1)
        self.assertEqual(self.count("daily_picks"),3)

    def test_skip_starts_fresh_window_and_late_skip_cannot_consume_next(self):
        self.publish()
        self.start()
        result=self.skip(1,now=NOW+timedelta(seconds=10))
        self.assertEqual(result["scorecard"]["remaining_seconds"],25)
        self.assertEqual(result["scorecard"]["passed"],1)
        late=self.skip(2,now=NOW+timedelta(seconds=35))
        self.assertEqual(late["submission_status"],"time_expired")
        self.assertEqual(late["scorecard"]["current_question"]["position"],3)
        self.assertEqual(late["scorecard"]["remaining_seconds"],25)
        self.assertEqual(late["scorecard"]["timed_out"],1)
        self.assertEqual(late["scorecard"]["passed"],1)
        final=self.skip(3,now=NOW+timedelta(seconds=40))["scorecard"]
        self.assertEqual(final["completion_reason"],"all_resolved")
        self.assertEqual(final["timed_out"],1)
        self.assertEqual(final["passed"],2)
        self.assertFalse(final["qualifies_for_streak"])

    def test_disconnect_catches_up_without_extra_time(self):
        self.publish()
        self.start()
        card=self.start(now=NOW+timedelta(seconds=68))
        self.assertEqual(card["current_question"]["position"],3)
        self.assertEqual(card["remaining_seconds"],7)
        self.assertEqual(card["timed_out"],2)
        self.assertEqual(card["passed"],0)
        self.assertEqual(self.count("daily_picks"),2)
        self.assertEqual(self.count("rarity_votes"),0)
        self.assertEqual(self.start(now=NOW+timedelta(seconds=75))["timed_out"],3)

    def test_late_report_rejected(self):
        self.publish()
        card=self.start()
        with self.assertRaisesRegex(ValueError,"unresolved current question"):
            daily.report(self.db,self.review_db,card["challenge_id"],PLAYER,1,"Unknown",now=NOW+timedelta(seconds=25))
        self.assertEqual(self.start(now=NOW+timedelta(seconds=25))["current_question"]["position"],2)

    def test_pass_cannot_extend_expired_round(self):
        self.publish()
        self.start()
        now=NOW+timedelta(seconds=75)
        result=self.skip(1,now=now)
        self.assertEqual(result["submission_status"],"time_expired")
        self.assertEqual(result["scorecard"]["timed_out"],3)
        self.assertEqual(self.count("daily_picks"),3)
        self.assertFalse(result["scorecard"]["qualifies_for_streak"])

    def test_timeout_after_success_is_immutable(self):
        self.publish()
        self.start()
        self.answer()
        deadline=NOW+timedelta(minutes=5)
        first=self.start(now=deadline)
        second=self.start(now=deadline+timedelta(seconds=50))
        self.assertEqual(first,second)
        self.assertEqual(self.answer(now=deadline)["submission_status"],"duplicate")
        self.assertEqual(first["timed_out"],2)
        self.assertTrue(first["qualifies_for_streak"])

    def test_streak_finalizes_elapsed_round_without_another_start(self):
        self.publish()
        self.start()
        self.answer()
        self.assertEqual(daily.streak(self.db,PLAYER,now=NOW+timedelta(days=1))["current_streak"],1)
        card=daily.scorecard(self.db,PLAYER,DAY,now=NOW+timedelta(days=1))
        self.assertEqual(card["completion_reason"],"timeout")

    def test_timer_capped_at_midnight(self):
        near_midnight=datetime(2026,12,19,18,29,30,tzinfo=timezone.utc)
        self.publish(now=near_midnight)
        card=self.start(now=near_midnight)
        self.assertEqual(card["remaining_seconds"],25)
        self.assertEqual(datetime.fromisoformat(card["deadline_at"]),near_midnight+timedelta(seconds=25))
        second=self.start(now=near_midnight+timedelta(seconds=25))
        self.assertEqual(second["remaining_seconds"],5)
        archive=daily.scorecard(self.db,PLAYER,DAY,now=near_midnight+timedelta(seconds=30))
        self.assertEqual(archive["completion_reason"],"timeout")

    def test_completed_early_keeps_actual_completion_time(self):
        self.publish([TN])
        self.start()
        card=self.answer(now=NOW+timedelta(seconds=20))["scorecard"]
        self.assertEqual(card["completion_reason"],"all_resolved")
        self.assertEqual(datetime.fromisoformat(card["completed_at"]),NOW+timedelta(seconds=20))
        self.assertEqual(card["timed_out"],0)
        self.assertEqual(self.start(now=NOW+timedelta(minutes=6)),card)

    def test_legacy_published_challenge_remains_untimed(self):
        self.publish()
        # Build an exact v1 challenge payload to simulate a pre-upgrade DB.
        with closing(sqlite3.connect(self.db)) as conn,conn:
            payload=json.loads(conn.execute("SELECT payload FROM daily_challenges").fetchone()[0])
            payload.pop("question_duration_seconds")
            payload["policy"]="daily-v1"
            encoded=rarity._json(payload)
            legacy_id=rarity._digest(encoded)
            conn.execute("UPDATE daily_challenges SET payload=?,digest=?",(encoded,legacy_id))
        card=self.start()
        self.assertEqual(card["challenge_id"],legacy_id)
        self.assertIsNone(card["duration_seconds"])
        self.assertIsNone(card["deadline_at"])
        card=self.answer(now=NOW+timedelta(minutes=10))["scorecard"]
        self.assertEqual(card["accepted"],1)
        archive=daily.scorecard(self.db,PLAYER,DAY,now=NOW+timedelta(days=1))
        self.assertEqual(archive["status"],"expired")

    def test_frozen_v2_challenge_retains_round_timer(self):
        self.publish()
        with closing(sqlite3.connect(self.db)) as conn,conn:
            payload=json.loads(conn.execute("SELECT payload FROM daily_challenges").fetchone()[0])
            payload.pop("question_duration_seconds")
            payload.update(policy="daily-v2",duration_seconds=300)
            encoded=rarity._json(payload)
            conn.execute("UPDATE daily_challenges SET payload=?,digest=?",(encoded,rarity._digest(encoded)))
        card=self.start()
        self.assertEqual(card["timer_mode"],"round")
        self.assertEqual(card["remaining_seconds"],300)
        next_card=self.skip(1,now=NOW+timedelta(seconds=60))["scorecard"]
        self.assertEqual(next_card["deadline_at"],card["deadline_at"])
        self.assertEqual(next_card["remaining_seconds"],240)
        final=self.start(now=NOW+timedelta(seconds=300))
        self.assertEqual(final["timed_out"],2)
        self.assertEqual(final["passed"],1)
        self.assertEqual(self.count("daily_picks"),1)

    def test_full_default_seven_question_round(self):
        card=self.start()
        self.assertEqual(card["question_count"],7)
        for pos in range(1,8):
            card=self.skip(pos)["scorecard"]
        self.assertEqual(card["status"],"completed")
        self.assertEqual(card["passed"],7)
        self.assertEqual(card["timed_out"],0)
        self.assertEqual(self.count("daily_picks"),7)

    def test_custom_question_limit_and_small_catalog(self):
        ids=[q["id"] for q in self.catalog["questions"]]
        with self.assertRaises(ValueError):
            self.publish(ids[:11])
        card=self.publish(ids[:10])
        self.assertEqual(card["question_count"],10)
        small={**self.catalog,"questions":[q for q in self.catalog["questions"] if not daily.specialist_question(q)][:2]}
        self.assertEqual(len(daily.default_questions(small,DAY)),2)

    def test_concurrent_timeout_idempotent(self):
        self.publish()
        self.start()
        deadline=NOW+timedelta(minutes=5)
        with ThreadPoolExecutor(max_workers=4) as pool:
            cards=list(pool.map(lambda _:self.start(now=deadline),range(4)))
        self.assertTrue(all(c==cards[0] for c in cards))
        self.assertEqual(cards[0]["timed_out"],3)
        self.assertEqual(self.count("daily_picks"),3)

    def test_v4_reveal_is_persisted_and_next_timer_is_idempotent(self):
        # Simulate a v4 daily frozen before recognition estimates were introduced.
        with patch("engine.daily.estimates.for_question",return_value={}):
            published=daily.publish(self.db,self.catalog,question_ids=PICK,now=NOW)
        first=daily.start(self.db,self.catalog,PLAYER,now=NOW)
        self.assertTrue(first["reveal_mode"])
        self.assertEqual(first["game_score"],0)
        self.assertEqual(first["phase"],"question")
        answer=self.answer(now=NOW+timedelta(seconds=8))["scorecard"]
        self.assertEqual(answer["phase"],"reveal")
        self.assertIsNone(answer["deadline_at"])
        self.assertNotIn("current_question",answer)
        self.assertEqual(answer["next_position"],2)
        self.assertEqual(answer["game_score"],10)
        self.assertEqual(answer["results"][0]["points_basis"],"starter")
        self.assertIsNone(answer["results"][0]["rarity"]["points"])
        later=NOW+timedelta(minutes=2)
        waiting=daily.start(self.db,self.catalog,PLAYER,now=later)
        self.assertEqual(waiting,answer)
        with self.assertRaisesRegex(ValueError,"Resolve the current question first"):
            self.answer(2,"Thalapathi",now=later)
        with self.assertRaisesRegex(ValueError,"Resolve the current question first"):
            daily.advance(self.db,published["challenge_id"],PLAYER,3,now=later)
        next_card=daily.advance(self.db,published["challenge_id"],PLAYER,2,now=later)
        self.assertEqual(next_card["current_question"]["position"],2)
        self.assertEqual(next_card["remaining_seconds"],25)
        retry=daily.advance(self.db,published["challenge_id"],PLAYER,2,now=later+timedelta(seconds=8))
        self.assertEqual(retry["remaining_seconds"],17)
        self.assertEqual(retry["deadline_at"],next_card["deadline_at"])
        timed=daily.scorecard(self.db,PLAYER,now=later+timedelta(seconds=25))
        self.assertEqual(timed["phase"],"reveal")
        self.assertEqual(timed["timed_out"],1)
        self.assertEqual(timed["game_score"],10)
        self.assertNotIn("current_question",timed)
        third=daily.advance(self.db,published["challenge_id"],PLAYER,3,now=later+timedelta(seconds=90))
        self.assertEqual(third["remaining_seconds"],25)
        done=self.skip(3,now=later+timedelta(seconds=91))["scorecard"]
        self.assertEqual(done["status"],"completed")
        self.assertEqual(done["game_score"],10)
        self.assertIsNone(done["total_points"])
        self.assertEqual(self.count("rarity_votes"),1)

    def test_v4_midnight_expiry_while_waiting_for_continue(self):
        near=datetime(2026,12,19,18,29,40,tzinfo=timezone.utc)
        daily.publish(self.db,self.catalog,question_ids=PICK,now=near)
        daily.start(self.db,self.catalog,PLAYER,now=near)
        self.answer(now=near+timedelta(seconds=5))
        archived=daily.scorecard(self.db,PLAYER,DAY,now=near+timedelta(seconds=20))
        self.assertEqual(archived["status"],"completed")
        self.assertEqual(archived["timed_out"],2)
        self.assertEqual(archived["game_score"],10)
        self.assertEqual(archived["completion_reason"],"timeout")
        self.assertEqual(self.count("rarity_votes"),1)

    def test_v4_measured_reward_keeps_rarity_and_game_score_distinct(self):
        for i in range(100):
            rarity.record(self.db,self.catalog,TN,"sample%03d"%i,"Coimbatore")
        pub=daily.publish(self.db,self.catalog,question_ids=[TN,MANI],now=NOW)
        daily.start(self.db,self.catalog,PLAYER,now=NOW)
        card=self.answer(raw="Ariyalur")["scorecard"]
        self.assertEqual(card["total_points"],500)
        self.assertEqual(card["game_score"],75)
        self.assertEqual(card["results"][0]["points_basis"],"blended")
        self.assertEqual(card["results"][0]["game_rarity"]["measured_weight"],0)
        self.assertEqual(card["blended_answers"],1)
        daily.advance(self.db,pub["challenge_id"],PLAYER,2,now=NOW)
        final=self.answer(2,"Thalapathi")["scorecard"]
        self.assertEqual(final["total_points"],500)
        self.assertEqual(final["game_score"],85)
        self.assertEqual(final["starter_answers"],0)
        self.assertEqual(final["estimated_answers"],1)

    def test_estimated_rarity_is_frozen_while_measured_observations_stay_separate(self):
        pub=daily.publish(self.db,self.catalog,question_ids=[TN],now=NOW)
        daily.start(self.db,self.catalog,PLAYER,now=NOW)
        # Changes to the editable estimate table cannot change a published daily.
        with patch("engine.daily.estimates.for_question",return_value={}):
            card=self.answer(raw="Ariyalur")["scorecard"]
            self.assertEqual(card["game_score"],75)
            self.assertEqual(card["estimated_answers"],1)
            self.assertEqual(card["starter_answers"],0)
            self.assertIsNone(card["total_points"])
            r=card["results"][0]
            self.assertEqual(r["points_basis"],"estimate")
            self.assertEqual(r["estimated_rarity"]["tier_id"],"deep_cut")
            self.assertEqual(r["rarity"]["tier_id"],"unranked")
            self.assertIsNone(r["rarity"]["points"])
            self.assertEqual(self.count("rarity_votes"),1)
            self.assertEqual(card,daily.scorecard(self.db,PLAYER,now=NOW))
        self.assertEqual(daily.today(self.db,now=NOW)["challenge_id"],pub["challenge_id"])

    def test_cli_unicode_and_complete_round(self):
        env={**os.environ,"PYTHONUTF8":"0","PYTHONIOENCODING":"cp1252"}
        def run(*args):
            return json.loads(subprocess.check_output([sys.executable,"-m","engine","--rarity-db",str(self.db),*args],env=env).decode("utf-8"))
        run("daily-publish","--questions",TN)
        card=run("daily-start",PLAYER)
        card=run("daily-answer",card["challenge_id"],PLAYER,"1","Coimbatore","--locale","ml")["scorecard"]
        self.assertEqual(card["status"],"completed")
        self.assertIn("⬜",card["share_text"])
        self.assertEqual(run("daily-streak",PLAYER)["current_streak"],1)

if __name__=="__main__":
    unittest.main()
