"""Phase 8.5 diagnostics and explicit no-go release gate."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from engine.catalog import build_catalog, normalize
from tools import culture_validation as validation, culture_benchmark as bench
from tools.culture_playtest import culture_questions


class CultureValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report, cls.rows = validation.run()

    def test_frozen_validation_is_reproducible(self):
        expected = json.loads((validation.FIXTURES / "observed.json").read_text(encoding="utf-8"))
        self.assertEqual(self.report, expected)
        self.assertEqual(self.report["question_count"], 40)
        self.assertEqual(self.report["diagnostics"]["comparison_cases"], 1225)
        self.assertEqual(self.report["diagnostics"]["editorial"]["positive_cases"], 727)
        self.assertEqual(self.report["diagnostics"]["editorial"]["negative_cases"], 400)

    def test_candidate_is_actual_preview_and_unchanged(self):
        self.assertTrue(self.report["candidate_identical"])
        self.assertEqual(self.report["staged_memberships"], 0)
        self.assertEqual(self.report["legacy_memberships"], 2045)
        self.assertEqual(self.report["fingerprints_preserved"], 172)
        self.assertEqual(self.report["frozen_cases"], 4642)
        self.assertFalse(self.report["frozen_changes"])
        self.assertFalse(self.report["diagnostics"]["changes"])
        self.assertEqual(self.report["diagnostics"]["legacy_metrics"], self.report["diagnostics"]["candidate_metrics"])

    def test_archive_invariance_replays_actual_candidate(self):
        archive = self.report["archive"]
        self.assertEqual(archive["synthetic_challenges"], 4)
        self.assertEqual(archive["canonical_reward_records"], 2045)
        self.assertEqual(archive["stored_pick_receipts"], 4)
        self.assertEqual(archive["replay_checks"], 40)
        self.assertTrue(archive["score_maps_identical"])
        self.assertFalse(archive["real_player_db_used"])

    def test_input_groups_are_disjoint_and_novelty_is_honest(self):
        keys = {(r["question_id"], normalize(r["raw"])) for r in self.rows}
        self.assertEqual(len(keys), len(self.rows))
        old, _ = bench.load_baseline()
        previous = {(r["question_id"], normalize(r["raw"])) for r in old}
        for r in self.rows:
            self.assertEqual(r["previous_normalized_input"], (r["question_id"], normalize(r["raw"])) in previous)
        s = self.report["diagnostics"]
        self.assertEqual(s["previous_normalized_inputs"] + s["novel_normalized_inputs"]["cases"], len(self.rows))
        self.assertEqual(s["novel_normalized_inputs"]["cases"], 542)
        self.assertFalse(self.report["human_reviewed"])

    def test_mismatched_identity_is_not_credited(self):
        row = {"expected_names": ["Ajanta Caves"]}
        self.assertEqual(validation.classify(row, {"status":"accepted", "answer":{"name":"Ellora Caves"}}),
                         "positive_direct_identity_review")
        self.assertEqual(validation.classify(row, {"status":"accepted", "answer":{"name":"Ajanta caves"}}),
                         "positive_direct_identity")
        self.assertEqual(validation.classify(row, {"status":"confirm", "candidates":[{"name":"Ellora Caves"}]}),
                         "positive_suggestion_identity_review")
        self.assertEqual(validation.classify(row, {"status":"confirm", "candidates":[{"name":"Ajanta Caves"}]}),
                         "positive_correct_suggestion")

    def test_negative_suggestions_are_separate_from_incorrect_acceptance(self):
        row = {"expected_names":[]}
        self.assertEqual(validation.classify(row, {"status":"accepted", "answer":{"name":"anything"}}),
                         "negative_accepted")
        self.assertEqual(validation.classify(row, {"status":"confirm","candidates":[{"name":"candidate"}]}),
                         "negative_suggestion")
        self.assertEqual(validation.classify(row, {"status":"not_found"}), "negative_rejected")

    def test_quality_gate_discloses_failing_quality_not_false_pass(self):
        gate = self.report["release_gate"]
        self.assertEqual(gate["decision"], "NO_GO")
        self.assertFalse(gate["production_activation"])
        self.assertIn("editorial_recognition_below_95_percent", gate["reasons"])
        self.assertIn("independent_human_label_review_missing", gate["reasons"])
        self.assertIn("known_frozen_regression_gaps", gate["reasons"])
        self.assertEqual(self.report["diagnostics"]["editorial"]["negative_direct_accept_count"], 0)
        self.assertEqual(self.report["diagnostics"]["editorial"]["not_found_count"], 131)
        self.assertLess(self.report["diagnostics"]["editorial"]["optimistic_recognition_pct"], 95)

    def test_quality_gate_uses_counts_not_rounded_percentages(self):
        r = deepcopy(self.report)
        r["diagnostics"]["editorial"].update(positive_cases=10001, recognition_count=9500)
        r["diagnostics"]["editorial"]["recognition_pct"] = 95.0
        self.assertIn("editorial_recognition_below_95_percent", validation.gate(r)["reasons"])

    def test_input_freeze_rejects_modification(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixtures"
            shutil.copytree(validation.FIXTURES, path)
            with (path / "regional.txt").open("a", encoding="utf-8") as f:
                f.write("# changed after selection\n")
            with self.assertRaisesRegex(ValueError, "Frozen validation input changed"):
                validation.load_inputs(culture_questions(build_catalog(bench.DATA)), path)

    def test_review_queue_is_unapproved_and_only_contains_unresolved(self):
        queue = validation.review_queue(self.rows)
        self.assertEqual(sum(len(q["cases"]) for q in queue), self.report["review_queue"]["cases"])
        self.assertEqual(validation.digest(queue), self.report["review_queue"]["sha256"])
        for q in queue:
            for row in q["cases"]:
                self.assertEqual(row["review_status"], "unreviewed")
                self.assertNotIn(row["observed"]["classification"],
                                 {"positive_direct_identity", "positive_correct_suggestion", "negative_rejected"})

    def test_real_matcher_change_produces_diff(self):
        old = build_catalog(bench.DATA)
        new = deepcopy(old)
        q = culture_questions(new)["culture-dynasties"]
        q["suffixes"].append("dynasty")
        case = next(r for r in self.rows if r["question_id"] == q["id"] and r["raw"] == "Chola dynasty")
        report, _ = validation.evaluate([case], old, new, [])
        self.assertEqual(len(report["changes"]), 1)
        self.assertEqual(report["changes"][0]["legacy"]["status"], "not_found")
        self.assertEqual(report["changes"][0]["candidate"]["status"], "accepted")
