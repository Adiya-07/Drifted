"""Phase 8.3. All proposed evidence/decisions below are synthetic fixtures.

No fixture is factual verification or a committed gameplay membership.
"""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from engine.catalog import question_fingerprint
from tools import culture_memberships as m
from tools import culture_entities as p


class MembershipWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog, cls.tables, cls.baseline_report = m.load_context()
        cls.questions = m.culture_questions(cls.catalog)
        cls.day = "2026-12-28"

    def proposal(self, qid="culture-harvest-festivals",
                 eid="ce-casual-indian-festivals-aadi-perukku", **overrides):
        kwargs = dict(question_id=qid, entity_id=eid, source_id=self.questions[qid]["source_ids"][0],
                      locator="SYNTHETIC TEST — not factual evidence",
                      reason="Test eligibility claim, not an actual review",
                      proposed_by="fixture", proposed_at=self.day)
        kwargs.update(overrides)
        return m.new_proposal(self.catalog, self.tables, **kwargs)

    def decision(self, proposal, action="verified", **overrides):
        args = dict(action=action, reviewer="fixture-reviewer", reviewed_at=self.day,
                    reason="Synthetic decision, never use in live data")
        args.update(overrides)
        return m.decision_for(proposal, **args)

    def preview(self, proposals=(), decisions=()):
        return m.preview(self.catalog, self.tables, list(proposals), list(decisions))

    def test_empty_ledgers_preserve_everything(self):
        catalog, report = self.preview()
        self.assertEqual(catalog, self.catalog)
        self.assertEqual(report["fingerprints_preserved"], 172)
        self.assertEqual(report["benchmark"]["case_count"], 4642)
        self.assertFalse(report["benchmark"]["changes"])
        self.assertFalse(report["production_activation"])

    def test_proposed_rejected_and_excluded_never_project(self):
        row = self.proposal()
        for status, decisions in (("proposed", []), ("rejected", [self.decision(row, "rejected")]),
                                  ("excluded", [self.decision(row, "excluded")])):
            with self.subTest(status=status):
                candidate, report = self.preview([row], decisions)
                self.assertEqual(candidate, self.catalog)
                self.assertEqual(report["statuses"][status], 1)
                self.assertEqual(report["staged_memberships"], 0)

    def test_verified_candidate_only_has_scoped_canonical(self):
        baseline = deepcopy(self.catalog)
        row = self.proposal()
        candidate, report = self.preview([row], [self.decision(row)])
        qid = row["question_id"]
        q = m.culture_questions(candidate)[qid]
        aid = m.answer_id(qid, row["entity_id"])
        added = next(a for a in q["answers"] if a["id"] == aid)
        self.assertEqual(added, {"id": aid, "name": "Aadi Perukku",
                                 "source_ids": [row["source_id"]], "aliases": []})
        self.assertEqual(q["version"], self.questions[qid]["version"] + 1)
        self.assertEqual(q["expected_answers"], self.questions[qid]["expected_answers"] + 1)
        self.assertEqual(report["staged_memberships"], 1)
        self.assertEqual(report["fingerprints_preserved"], 171)
        self.assertEqual(report["changed_questions"][0]["question_id"], qid)
        self.assertNotEqual(question_fingerprint(candidate, q),
                            question_fingerprint(self.catalog, self.questions[qid]))
        self.assertEqual(self.catalog, baseline)
        self.assertFalse(report["production_activation"])

    def test_exclusion_after_verification_restores_baseline(self):
        row = self.proposal()
        approved = self.decision(row)
        denied = self.decision(row, "excluded")
        candidate, report = self.preview([row], [approved, denied])
        self.assertEqual(candidate, self.catalog)
        self.assertEqual(report["statuses"]["excluded"], 1)
        with self.assertRaisesRegex(ValueError, "Illegal membership state transition"):
            self.preview([row], [approved, denied, approved])

    def test_rejected_never_reactivated(self):
        row = self.proposal()
        with self.assertRaisesRegex(ValueError, "Illegal membership state transition"):
            self.preview([row], [self.decision(row, "rejected"), self.decision(row)])

    def test_stale_question_and_edited_evidence_refused(self):
        row = self.proposal()
        stale = dict(row, question_fingerprint="0"*64)
        with self.assertRaisesRegex(ValueError, "Stale proposal"):
            self.preview([stale])
        edited = dict(row, locator="changed after review")
        with self.assertRaisesRegex(ValueError, "edited proposal"):
            self.preview([edited], [self.decision(row)])

    def test_no_unregistered_source_empty_reason_or_missing_reviewer(self):
        row = self.proposal()
        for key, value, error in (("source_id", "not-a-source", "Evidence source"),
                                  ("locator", "", "evidence locator"),
                                  ("reason", "", "proposal scope reasoning")):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, error):
                self.preview([dict(row, **{key: value})])
        with self.assertRaisesRegex(ValueError, "reviewer"):
            self.preview([row], [self.decision(row, reviewer="")])
        with self.assertRaisesRegex(ValueError, "review reason"):
            self.preview([row], [self.decision(row, reason="")])

    def test_invalid_dates_and_orphan_decision(self):
        row = self.proposal()
        with self.assertRaisesRegex(ValueError, "predates"):
            self.preview([row], [self.decision(row, reviewed_at="2026-12-27")])
        with self.assertRaisesRegex(ValueError, "Orphan"):
            self.preview([], [self.decision(row)])
        with self.assertRaises(ValueError):
            self.preview([dict(row, proposed_at="2026-02-30")])

    def test_no_existing_or_duplicate_memberships(self):
        row = self.proposal()
        with self.assertRaisesRegex(ValueError, "duplicate proposal_id"):
            self.preview([row, row])
        with self.assertRaisesRegex(ValueError, "existing membership"):
            self.preview([self.proposal("casual-indian-festivals")])

    def test_homonym_and_alias_collision_blocked_at_approval(self):
        for qid, eid in (("culture-harvest-festivals", "ce-p4-indian-dances-bihu"),
                         ("culture-indian-embroidery", "ce-p4-indian-languages-toda")):
            with self.subTest(qid=qid):
                row = self.proposal(qid, eid)
                self.assertEqual(self.preview([row])[0], self.catalog)
                with self.assertRaisesRegex(ValueError, "collides"):
                    self.preview([row], [self.decision(row)])

    def test_frozen_wrong_category_control_blocks_even_verified(self):
        row = self.proposal("culture-classical-dance", "ce-p4-indian-dances-bhangra")
        # A reviewer field does not override a genuine golden negative.
        with self.assertRaisesRegex(ValueError, "frozen negative control"):
            self.preview([row], [self.decision(row)])

    def test_diff_reports_changed_unlabelled_inputs(self):
        # Deliberately NOT a real eligibility decision: demonstrates that
        # the report surfaces a delta even absent a labelled control.
        row = self.proposal(eid="ce-casual-indian-festivals-diwali")
        candidate, report = self.preview([row], [self.decision(row)])
        target = m.culture_questions(candidate)[row["question_id"]]
        staged = next(a for a in target["answers"] if a["id"] == m.answer_id(row["question_id"], row["entity_id"]))
        self.assertTrue(any(r["entity_id"] == row["entity_id"] for r in self.tables["aliases"]))
        self.assertEqual(staged["aliases"], [])
        self.assertEqual(report["benchmark"]["change_counts"], {"newly_accepted": 1})
        self.assertEqual(report["benchmark"]["changes"][0]["raw"], "Diwali")
        self.assertFalse(report["production_activation"])

    def test_two_verified_additions_version_bumped_once(self):
        a = self.proposal()
        b = self.proposal(eid="ce-casual-indian-festivals-diwali")
        candidate, report = self.preview([a, b], [self.decision(a), self.decision(b)])
        qid = a["question_id"]
        q = m.culture_questions(candidate)[qid]
        self.assertEqual(q["version"], self.questions[qid]["version"] + 1)
        self.assertEqual(q["expected_answers"], self.questions[qid]["expected_answers"] + 2)
        self.assertEqual(report["staged_memberships"], 2)

    def test_export_isolated_no_overwrites_or_path_traversal(self):
        candidate, report = self.preview()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "build").mkdir()
            live = root / "build" / "catalog.json"
            live.write_text("do not touch", encoding="utf-8")
            folder = m.write_preview("test-run", candidate, report, root)
            self.assertEqual(json.loads((folder / "candidate-catalog.json").read_text(encoding="utf-8")), candidate)
            self.assertEqual(json.loads((folder / "review-report.json").read_text(encoding="utf-8")), report)
            self.assertEqual(live.read_text(encoding="utf-8"), "do not touch")
            with self.assertRaises(FileExistsError):
                m.write_preview("test-run", candidate, report, root)
            with self.assertRaisesRegex(ValueError, "simple folder"):
                m.write_preview("../catalog", candidate, report, root)

    def test_cli_validates_before_mutating_and_locks(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for filename, fields in (("membership-proposals.csv", m.PROPOSALS),
                                     ("membership-decisions.csv", m.DECISIONS)):
                p.write_table(folder / filename, fields, [])
            row = self.proposal("culture-classical-dance", "ce-p4-indian-dances-bhangra")
            pfile = folder / "membership-proposals.csv"
            dfile = folder / "membership-decisions.csv"
            m.replace_table(pfile, m.PROPOSALS, [row])
            before = dfile.read_bytes()
            with patch.object(m, "LEDGER", folder), patch.object(
                    m, "load_context", return_value=(self.catalog, self.tables, self.baseline_report)), patch(
                    "sys.argv", ["culture_memberships", "review", row["proposal_id"], "verified",
                                 "--reviewer", "fixture", "--reason", "synthetic", "--date", self.day]), redirect_stdout(
                    io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(m.main(), 1)
            self.assertEqual(dfile.read_bytes(), before)
            self.assertFalse((folder / ".membership-edit.lock").exists())
            with m.edit_lock(folder):
                with self.assertRaisesRegex(ValueError, "locked"):
                    with m.edit_lock(folder):
                        self.fail("concurrent writer acquired lock")
            self.assertFalse((folder / ".membership-edit.lock").exists())


if __name__ == "__main__":
    unittest.main()
