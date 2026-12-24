import unittest
from pathlib import Path
from engine import estimates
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
        self.assertEqual(seen,{"common","familiar","rare","deep_cut"})
        self.assertIsNone(estimates.receipt({},"new-answer"))
