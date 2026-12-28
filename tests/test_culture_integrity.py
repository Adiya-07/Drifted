"""Phase 8.4 integrity gates; synthetic conflicts never enter the game."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from engine.match import AnswerMatcher
from tools import culture_entities as p
from tools import culture_integrity as i
from tools import culture_memberships as m


class CultureIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog, cls.tables, _ = m.load_context()
        cls.links = p.read_table(p.PILOT / "identity-links.csv", p.LINK_COLUMNS)
        cls.qs = i.culture_questions(cls.catalog)

    def test_live_inventory_and_provenance_audit(self):
        report = i.audit_integrity(self.catalog, self.tables, self.links)
        self.assertEqual(report["frozen_tables_verified"], 5)
        self.assertEqual(report["question_fingerprints_preserved"], 172)
        self.assertEqual(report["questions_audited"], 40)
        self.assertEqual(report["accepted_direct_witnesses_checked"], 9033)
        self.assertEqual(report["in_question_conflicts"], [])
        self.assertEqual(report["unresolved_canonical_overlap_groups"], 172)
        self.assertEqual(report["cross_question_exact_overlap_groups"], 308)
        self.assertEqual(report["cross_question_fold_overlap_groups"], 21)
        counts = report["provenance"]["counts"]
        for key, value in {"broad_memberships": 809, "memberships_item_record": 1236,
                           "broad_aliases": 438, "aliases_item_record": 1459,
                           "pending_aliases": 13, "unknown_language_aliases": 1897,
                           "source_licence_review": 85}.items():
            self.assertEqual(counts[key], value, key)
        self.assertFalse(report["production_activation"])

    def test_independent_frozen_digest_detects_coherent_link_edit(self):
        # Editorial metadata can change without changing legacy projection
        # or seed table rows. Frozen digest still catches it.
        changed = deepcopy(self.links)
        changed[0]["reviewer"] = "different-reviewer"
        self.assertEqual(p.seed_tables(self.catalog, p.DATA, changed), self.tables)
        with self.assertRaisesRegex(ValueError, "identity-links.csv"):
            i.check_frozen(self.catalog, self.tables, changed)

    def test_frozen_alias_and_question_tampering_detected(self):
        tables = deepcopy(self.tables)
        tables["aliases"][0]["language"] = "ta"
        with self.assertRaisesRegex(ValueError, "aliases.csv"):
            i.check_frozen(self.catalog, tables, self.links)
        catalog = deepcopy(self.catalog)
        catalog["questions"][0]["version"] += 1
        with self.assertRaisesRegex(ValueError, "fingerprints changed"):
            i.check_frozen(catalog, self.tables, self.links)

    def test_provenance_checks_missing_wrong_source_and_document_locator(self):
        for kind in ("memberships", "aliases"):
            with self.subTest(kind=kind):
                tables = deepcopy(self.tables)
                row = next(r for r in tables[kind] if r["evidence_scope"] == "item_record")
                record = json.loads(row["evidence_json"])
                record[0]["locator"] = "invented locator"
                row["evidence_json"] = json.dumps(record)
                with self.assertRaisesRegex(ValueError, "Item evidence mismatch"):
                    i.provenance(self.catalog, tables)
        tables = deepcopy(self.tables)
        tables["aliases"][0]["source_ids"] = "unregistered-source"
        with self.assertRaisesRegex(ValueError, "out-of-scope"):
            i.provenance(self.catalog, tables)

    def test_scope_and_unknown_licence_cannot_be_promoted(self):
        tables = deepcopy(self.tables)
        row = next(r for r in tables["memberships"] if r["evidence_scope"] == "answer_reference_only")
        row["evidence_scope"] = "item_record"
        with self.assertRaisesRegex(ValueError, "Evidence scope mismatch"):
            i.provenance(self.catalog, tables)
        tables = deepcopy(self.tables)
        tables["sources"][0]["license_id"] = "CC0-1.0"
        with self.assertRaisesRegex(ValueError, "Unverified licence"):
            i.provenance(self.catalog, tables)

    def test_latin_fold_is_lossy_and_non_latin_not_folded(self):
        self.assertEqual(i.fold_latin("pazham"), i.fold_latin("paalam"))
        self.assertEqual(i.fold_latin("Kancheepuram silk"), i.fold_latin("Kanchipuram silk"))
        self.assertIsNone(i.fold_latin("தமிழ்"))
        self.assertIsNone(i.fold_latin("Tamil தமிழ்"))
        self.assertIsNone(i.fold_latin("123"))
        # Folding does not change lookup or confer acceptance.
        q = self.synthetic_question([self.answer("fruit", "pazham")])
        result = AnswerMatcher({"questions": [q]}).validate(q["id"], "paalam")
        self.assertNotEqual(result["status"], "accepted")

    @staticmethod
    def answer(aid, name, aliases=()):
        return {"id": aid, "name": name, "aliases": list(aliases), "source_ids": []}

    def synthetic_question(self, answers, endings=None):
        q = deepcopy(self.qs["religion-tamil-temples"])
        q["answers"] = answers
        q["suffixes"] = [] if endings is None else endings
        return q

    @staticmethod
    def guard(before, after):
        return i.guard_preview({"questions": [before]}, {"questions": [after]}, [before["id"]])

    def test_same_entity_alias_keys_do_not_count_as_conflicts(self):
        q = self.synthetic_question([self.answer("a", "Kanchipuram", [
            {"text": "Kanchi Puram", "basis": "reviewed"},
            {"text": "Kancheepuram", "basis": "reviewed"}])])
        self.assertEqual(i.question_conflicts(q), [])

    def test_pending_collision_detected_only_in_permissive_mode(self):
        before = self.synthetic_question([self.answer("a", "Alpha", [
            {"text": "Beta", "basis": "curated_pending_native_speaker_review"}])])
        after = deepcopy(before)
        after["answers"].append(self.answer("b", "Beta"))
        self.assertEqual(i.question_conflicts(after, pending=False), [])
        self.assertEqual(i.question_conflicts(after, pending=True)[0]["kind"], "exact")
        with self.assertRaisesRegex(ValueError, "New exact collision"):
            self.guard(before, after)

    def test_suffix_full_name_shadow_and_inverse(self):
        # Neither full key is an exact collision in isolation.
        before = self.synthetic_question([self.answer("a", "Example")], ["temple", "kovil"])
        after = deepcopy(before)
        after["answers"].append(self.answer("b", "Example Temple"))
        self.assertEqual(i.question_conflicts(after)[0]["kind"], "suffix_shadow")
        with self.assertRaisesRegex(ValueError, "suffix_shadow"):
            self.guard(before, after)
        inverse = self.synthetic_question([self.answer("b", "Example Temple")], ["temple", "kovil"])
        with self.assertRaisesRegex(ValueError, "suffix_shadow"):
            self.guard(inverse, after)

    def test_overlapping_suffix_fallbacks_without_stored_full_key(self):
        q = self.synthetic_question([self.answer("a", "Example"), self.answer("b", "Example Temp")],
                                    ["temple", "le"])
        conflicts = i.question_conflicts(q)
        self.assertTrue(any(r["kind"] == "suffix_shadow" and r["key"] == "exampletemple" for r in conflicts))

    def test_new_latin_fold_collision_is_quarantined(self):
        before = self.synthetic_question([self.answer("a", "pazham")])
        after = deepcopy(before)
        after["answers"].append(self.answer("b", "paalam"))
        with self.assertRaisesRegex(ValueError, "latin_fold"):
            self.guard(before, after)

    def test_distinct_addition_preserves_witnesses_both_modes(self):
        before = self.synthetic_question([self.answer("a", "Example", [
            {"text": "Alpha", "basis": "curated_pending_native_speaker_review"}])], ["temple"])
        after = deepcopy(before)
        after["answers"].append(self.answer("b", "Different"))
        report = self.guard(before, after)
        self.assertEqual(report["accepted_direct_witnesses_checked"], 6)
        self.assertEqual(report["new_conflicts"], 0)

    def test_guard_preserves_accepted_suffix_witnesses(self):
        # Test a removed answer/alias as a mutation, not a permitted edit.
        before = self.synthetic_question([self.answer("a", "Example")], ["temple"])
        after = self.synthetic_question([self.answer("b", "Different")], ["temple"])
        with self.assertRaisesRegex(ValueError, "change an accepted exact/suffix witness"):
            self.guard(before, after)

    def test_actual_cross_scope_fold_approval_blocked(self):
        qid = "p41-south-temples"
        row = m.new_proposal(self.catalog, self.tables, question_id=qid,
            entity_id="ce-religion-tamil-temples-thiruparankundram-murugan-temple",
            source_id=self.qs[qid]["source_ids"][0], locator="synthetic fixture",
            reason="synthetic fixture only", proposed_by="fixture", proposed_at="2026-12-28")
        decision = m.decision_for(row, action="verified", reviewer="fixture",
                                  reason="synthetic fixture only", reviewed_at="2026-12-28")
        candidate, _ = m.preview(self.catalog, self.tables, [row], [])
        self.assertEqual(candidate, self.catalog)
        with self.assertRaisesRegex(ValueError, "latin_fold"):
            m.preview(self.catalog, self.tables, [row], [decision])

    def test_url_evidence_host_guard_without_claiming_truth(self):
        source = "https://www.example.test/list"
        i.validate_locator("22:131", source)
        i.validate_locator("https://example.test/record/2", source)
        for raw in ("http://example.test/record", "https://bad.test/record",
                    "https://example.test@bad.test/record", "ftp://example.test/record",
                    "https://example.test:8080/record", "https:example.test/record"):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, "Evidence URL"):
                i.validate_locator(raw, source)

    def test_report_is_new_local_file_not_a_live_catalog(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = i.write_report("sample", {"example": True}, root)
            self.assertEqual(path, root / "build" / "culture-integrity" / "sample.json")
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"example": True})
            with self.assertRaises(FileExistsError):
                i.write_report("sample", {}, root)
            with self.assertRaisesRegex(ValueError, "simple identifier"):
                i.write_report("../catalog", {}, root)


if __name__ == "__main__":
    unittest.main()
