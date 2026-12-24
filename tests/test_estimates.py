import unittest
from pathlib import Path
from engine import estimates, daily
from engine.catalog import build_catalog

class EstimateTests(unittest.TestCase):
    def test_every_current_answer_has_a_provisional_tier_but_not_a_vote(self):
        catalog=build_catalog(Path(__file__).resolve().parents[1]/"data")
        seen=set()
        for q in catalog["questions"]:
            tiers=estimates.for_question(q)
            self.assertEqual(set(tiers),{a["id"] for a in q["answers"]})
            seen.update(tiers.values())
            self.assertEqual(estimates.for_question({**q,"version":q["version"]+1}),{})
        self.assertEqual(seen,{"common","familiar","rare","deep_cut","kodi"})
        self.assertIsNone(estimates.receipt({},"new-answer"))


    def test_every_ordinary_prompt_can_award_all_five_estimated_tiers(self):
        catalog=build_catalog(Path(__file__).resolve().parents[1]/"data")
        ordinary=[q for q in catalog["questions"] if daily.round_pool(q) and not daily.specialist_question(q)]
        self.assertGreaterEqual(len(ordinary),21)
        for q in ordinary:
            with self.subTest(question=q["id"]):
                self.assertEqual(set(estimates.for_question(q).values()),{"common","familiar","rare","deep_cut","kodi"})
                self.assertGreaterEqual(list(estimates.for_question(q).values()).count("kodi"),2)
