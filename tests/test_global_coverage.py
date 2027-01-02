"""Frozen editorial probes gate regressions, not public launch readiness."""
import unittest

from tools.global_coverage import cases, evaluate, packed_questions, FIXTURE
from engine.explore_match import ExploreMatcher


class GlobalCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.questions = packed_questions()

    def test_reviewed_regressions_and_fresh_diagnostic(self):
        baseline_cases = list(cases())
        fresh_cases = list(cases(FIXTURE.with_name("global_content_fresh.json")))
        self.assertEqual(len(baseline_cases),180)
        self.assertEqual(len(fresh_cases),60)
        self.assertFalse({q for q,_,_ in baseline_cases} & {q for q,_,_ in fresh_cases})
        for probes,minimum,expected_questions in ((baseline_cases,105,36),(fresh_cases,31,12)):
            report = evaluate(self.questions,probes)
            totals = report["totals"]
            self.assertEqual(len(report["themes"]),12)
            self.assertEqual(report["questions"],expected_questions)
            self.assertEqual(totals["outcomes"].get("false_accept",0),0)
            self.assertGreaterEqual(totals["direct_correct"]+totals["correct_suggestions"],minimum)

    def test_ball_game_repair_rejects_equipment_and_events(self):
        question=next(q for q in self.questions if q["id"]=="global12-sports-ball-game")
        matcher=ExploreMatcher(question)
        self.assertEqual(question["version"],2)
        for raw in ("ball","steal","no-hit game","perfect game","3-hitter"):
            self.assertNotEqual(matcher.validate(question["id"],raw)["status"],"accepted",raw)
        self.assertEqual(matcher.validate(question["id"],"basketball")["status"],"accepted")

    def test_repairs_have_sources_and_preserve_ranked_isolation(self):
        for q in self.questions:
            self.assertTrue(q["id"].startswith("global12-"))
            self.assertTrue(q["review_only"])
            self.assertEqual(set(q["source_ids"]),{s for a in q["answers"] for s in a["source_ids"]})
            self.assertEqual(len(q["answers"]),q["expected_answers"])
        self.assertGreaterEqual(sum(q["version"]>=2 for q in self.questions),14)
