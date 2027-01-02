from datetime import date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from engine import daily, estimates, season
from engine.catalog import build_catalog
from engine.match import AnswerMatcher
from tools.daily_recall import run


class SeasonTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(Path(__file__).resolve().parents[1] / "data")

    def test_calendar_under_real_publication(self):
        calendar, gems = season.load()
        by_id = {q["id"]: q for q in self.catalog["questions"]}
        self.assertEqual(set(calendar), {date(2027, 1, 3)+timedelta(days=i) for i in range(30)})
        self.assertEqual(set(gems),set().union(*calendar.values()))
        matcher = AnswerMatcher(self.catalog)
        with TemporaryDirectory() as folder:
            db = Path(folder)/"daily.db"
            now = datetime(2027, 1, 2, 12, tzinfo=daily.IST)
            recent = []
            for day, ids in sorted(calendar.items()):
                self.assertEqual(len(set(ids)), 7)
                self.assertFalse(set(ids) & set().union(*recent[-7:]))
                recent.append(ids)
                self.assertEqual(daily.planned_questions(db,self.catalog,day), list(ids))
                daily.publish(db,self.catalog,day,now=now)
                self.assertEqual(daily.planned_questions(db,self.catalog,day), list(ids))
                for key in ids:
                    q = by_id[key]
                    self.assertFalse(q.get("review_only"))
                    self.assertIn(daily.rotation_focus(q), {"international","general"})
                    name, note = gems[key]
                    self.assertTrue(0 < len(note) <= 115)
                    found = matcher.validate(key,name)
                    self.assertEqual(found["status"],"accepted",name)
                    self.assertEqual(found["answer"]["name"],name)
                    self.assertIn(found["answer"]["id"], estimates.for_question(q))

    def test_frozen_gem_is_available_only_after_resolution(self):
        with TemporaryDirectory() as folder:
            db = Path(folder)/"daily.db"
            now = datetime(2027,1,3,12,tzinfo=daily.IST)
            card = daily.start(db,self.catalog,"season-guest",now=now)
            self.assertNotIn("gem",card["current_question"])
            self.assertEqual(card["results"],[])
            name,note = season.load()[1][card["current_question"]["question_id"]]
            result = daily.answer(db,card["challenge_id"],"season-guest",1,name,now=now)["scorecard"]
            self.assertEqual(result["results"][0]["gem"],dict(name=name,note=note))
            self.assertEqual(result["phase"],"reveal")
            self.assertEqual(daily.start(db,self.catalog,"season-guest",now=now)["results"],result["results"])

    def test_daily_recall_no_new_false_positives(self):
        cases = run()
        self.assertEqual(len(cases),200)
        self.assertFalse(any(r["verdict"]=="false_accept" for r in cases))
        self.assertGreaterEqual(sum(r["verdict"]=="accepted" for r in cases),142)

    def test_season_sample_covers_each_prompt(self):
        cases = run(season_only=True)
        self.assertEqual(len(cases),200)
        self.assertEqual({r["question"] for r in cases}, set(season.load()[1]))
        self.assertFalse(any(r["verdict"]=="false_accept" for r in cases))
        self.assertGreaterEqual(sum(r["verdict"]=="accepted" for r in cases),136)
