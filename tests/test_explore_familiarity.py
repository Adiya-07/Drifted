"""No actual volunteer records used."""
from unittest import TestCase
from unittest.mock import patch

from engine import estimates, familiarity, practice, rarity


class FamiliarityTests(TestCase):
    def test_ties_and_sparse_questions(self):
        rank = familiarity.rank
        self.assertEqual(rank([None, 7, 7, 7, 7, 7]), ["rare"] * 6)
        self.assertEqual(rank([1, None, 0]), ["rare"] * 3)
        self.assertEqual(rank(list(range(100, 0, -1)))[::20], ["common","rare","rare","deep_cut","deep_cut"])
        self.assertEqual(rank([100, 80, 40, 30, 20, 0, 0])[-2:], ["kodi"] * 2)
        self.assertEqual(rank([5,4,3,2,1,None])[-1], "rare")

    def test_snapshot_and_editorial_controls(self):
        records = familiarity.snapshot()
        self.assertEqual(len(records), 281)
        self.assertEqual(sum(len(r["values"]) for r in records.values()), 260046)
        for row in records.values():
            self.assertIn(row["kind"], {"population", "editorial", "sitelinks"})
            self.assertTrue(all(v is None or type(v) is int and v >= 0 for v in row["values"]))
        edits = familiarity.overrides()
        self.assertEqual(edits["india-tamil-food"]["Dosa"], "common")
        self.assertEqual(edits["india-tamil-food"]["Arisi paruppu sadam"], "deep_cut")
        self.assertEqual(edits["p41-south-singers"]["Paal Dabba"], "deep_cut")
        self.assertTrue(all(set(t.values()) <= estimates.POINTS.keys() for t in edits.values()))

    def test_binding_policy_and_changed_answer_order(self):
        q = dict(id="test-pack", version=1, prompt="Name one",
                 answers=[dict(id=str(i), name=str(i)) for i in range(10)])
        record = dict(digest=familiarity.fingerprint(q), values=list(range(10)))
        with patch.object(familiarity, "snapshot", return_value={"test-pack": record}):
            tiers = estimates.for_question(q)
            self.assertEqual(estimates.receipt(tiers, "0"),
                             dict(points=1000, tier_id="kodi", policy_id="explore-familiarity-v1"))
            for change in [dict(version=2), dict(prompt="Different"), dict(answers=q["answers"][::-1])]:
                self.assertEqual(estimates.for_question({**q, **change}), {})

    def test_study_thresholds_and_vote_isolation(self):
        def score(n, live=0):
            sample = {"counts": {"b": n}, "sample_size": n}
            with patch.object(practice, "check", return_value={"status":"accepted","answer":{"id":"a"}}), \
                 patch.object(rarity, "stats", return_value={"counts":{"a":live},"sample_size":live}), \
                 patch.object(rarity, "_question", return_value={}), \
                 patch.object(estimates, "for_question", return_value=familiarity.ExploreTiers(a="common")):
                return practice.check_scored(None, {}, "q", "a", study={"q":sample})
        self.assertEqual(score(99)["points_basis"], "estimate")
        self.assertEqual(score(100)["game_rarity"]["measured_weight"], 0)
        self.assertEqual(score(400)["game_rarity"]["measured_weight"], .5)
        self.assertEqual(score(699)["points_basis"], "blended")
        self.assertEqual(score(700)["points_basis"], "rarity")
        self.assertEqual(score(700)["rarity"]["source"], "voluntary-blind-recall")
        self.assertEqual(score(700, 1)["rarity"]["sample_size"], 1)
        self.assertNotIn("source", score(700, 1)["rarity"])
