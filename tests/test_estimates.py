import unittest
from pathlib import Path
from engine import estimates, daily, rarity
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
        self.assertEqual(len(ordinary),105)
        for q in ordinary:
            with self.subTest(question=q["id"]):
                self.assertEqual(set(estimates.for_question(q).values()),{"common","familiar","rare","deep_cut","kodi"})
                self.assertGreaterEqual(list(estimates.for_question(q).values()).count("kodi"),2)


    def test_calibrated_trench_survives_transition_for_zero_observed_answer(self):
        estimate=estimates.receipt({"a":"kodi"},"a")
        for n in range(100,700):
            measured=rarity.score(0,n)
            receipt=estimates.calibrated_receipt(measured,estimate)
            self.assertEqual(receipt["tier_id"],"kodi",n)
            self.assertEqual(receipt["points"],1000)
            self.assertEqual(measured["count"],0)
        self.assertIsNone(estimates.calibrated_receipt(rarity.score(0,99),estimate))
        self.assertIsNone(estimates.calibrated_receipt(rarity.score(0,700),estimate))

    def test_calibration_common_answer_moves_toward_measured_without_fake_counts(self):
        estimate=estimates.receipt({"a":"kodi"},"a")
        rewards=[]
        for n in range(100,700):
            measured=rarity.score(n,n)
            blended=estimates.calibrated_receipt(measured,estimate)
            rewards.append(blended["points"])
            self.assertEqual(measured["points"],100)
        self.assertEqual(rewards[0],1000)
        self.assertEqual(rewards[-1],100)
        self.assertEqual(rewards,sorted(rewards,reverse=True))
        self.assertIsNone(estimates.calibrated_receipt(rarity.score(100,100),None))
