"""Scoring checks for expanded Explore, independent of real player observations."""
from pathlib import Path
import unittest

from engine import casual_geography, estimates, explore_priors, geography
from engine.catalog import build_catalog
from tools.global_audit import reward_audit


class ExplorePriorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        catalog = build_catalog(Path(__file__).resolve().parents[1] / "data")
        cls.mapping = {q["id"]: "regional" for q in catalog["questions"]}
        geography.extend(catalog, cls.mapping)
        cls.questions = {q["id"]: q for q in catalog["questions"]}

    def test_playable_generated_geography_has_all_tiers(self):
        selected = [self.questions[k] for k in casual_geography.PROMPTS if k.startswith("geo-rule-")]
        self.assertGreaterEqual(len(selected), 7)
        for q in selected:
            tiers = estimates.for_question(q)
            self.assertEqual(set(tiers), {a["id"] for a in q["answers"]})
            self.assertEqual(set(tiers.values()), set(estimates.POINTS), q["id"])
        self.assertFalse(reward_audit({"questions": selected}, self.mapping)["issues"])

    def test_priors_use_prompt_context_and_survive_reordering(self):
        countries, _ = geography.read_tables()
        for key, name, expected in [
            ("coast", "Japan", "familiar"), ("coast", "India", "common"),
            ("coast", "Tuvalu", "kodi"), ("coast", "Pakistan", "familiar"),
            ("flag-symbol-star", "Pakistan", "common"),
        ]:
            q = self.questions["geo-rule-" + key]
            answers = list(reversed(q["answers"]))
            tiers = explore_priors.geography(key, answers, countries, {"questions": []})
            self.assertEqual(tiers, q["explore_tiers"])
            self.assertEqual(tiers[next(a["id"] for a in answers if a["name"] == name)], expected)

    def test_city_inheritance_does_not_transfer_counts_or_mutate_source(self):
        original = self.questions["p41-india-cities"]
        self.assertNotIn("explore_tiers", original)
        source = estimates.for_question(original)
        q = self.questions["geo-rule-places-in"]
        target = estimates.for_question(q)
        by_name = {a["name"]: source[a["id"]] for a in original["answers"]}
        inherited = [a for a in q["answers"] if a["name"] in by_name
                     and target[a["id"]] == by_name[a["name"]] != "rare"]
        self.assertGreater(len(inherited), 300)
        self.assertTrue(set(source).isdisjoint(target))
        self.assertTrue(all(estimates.receipt(target, a["id"])["policy_id"] == "explore-familiarity-v1"
                            for a in inherited))

    def test_editorial_typos_and_conflicting_edits_fail(self):
        answers = [{"id": "a", "name": "Alpha"}]
        for bad in ({"kodi": "Alfa"}, {"common": "Alpha", "kodi": "Alpha"}, {"invalid": "Alpha"}):
            with self.assertRaises(ValueError):
                explore_priors.reviewed(answers, bad)

    def test_audit_distinguishes_flat_missing_and_concentrated(self):
        def bank(key, values):
            return dict(id=key, expanded_beta=True, answers=[{"id": i} for i in range(10)],
                        explore_tiers=dict(enumerate(values)))
        rows = [bank("flat", ["rare"]*10), bank("absent", []),
                bank("partial", ["common", "kodi"]), bank("invalid", ["typo"]*10),
                bank("skewed", ["rare"]*9 + ["familiar"]), bank("hidden", [])]
        mapping = {q["id"]: "regional" for q in rows}
        mapping["hidden"] = "global"
        report = reward_audit({"questions": rows}, mapping)
        self.assertEqual(report["distinct_prompts"], 5)
        self.assertEqual({i["question"] for i in report["issues"]}, {"flat", "partial", "absent", "invalid"})
        self.assertEqual(set(report["at_least_90_percent_one_tier"]), {"skewed"})
