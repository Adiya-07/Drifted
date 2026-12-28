"""Phase 8.2 shadow migration: preserve existing answer identity and scope."""
from copy import deepcopy
import unittest

from engine.catalog import build_catalog
from tools import culture_entities as pilot


class CultureEntityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(pilot.DATA)
        cls.tables = {name: pilot.read_table(pilot.PILOT / (name + ".csv"), fields)
                      for name, fields in pilot.TABLES.items()}
        cls.links = pilot.read_table(pilot.PILOT / "identity-links.csv", pilot.LINK_COLUMNS)
        cls.expected = pilot.seed_tables(cls.catalog, pilot.DATA, cls.links)
        cls.members = pilot.unique(cls.tables["memberships"], "legacy_answer_id")

    def test_frozen_projection_and_benchmark(self):
        result = pilot.check(self.catalog, self.tables, self.expected)
        for key, value in {
            "questions": 40, "legacy_memberships": 2045, "entities": 1819,
            "linked_entities": 178, "duplicate_memberships_consolidated": 226,
            "alias_assertions": 1897, "unique_entity_spellings": 1630,
            "pending_alias_assertions": 13, "sources": 85,
            "fingerprints_preserved": 172, "benchmark_cases": 4642,
            "benchmark_changes": 0, "catalog_identical": True,
        }.items():
            self.assertEqual(result[key], value, key)

    def eid(self, aid):
        return self.members[aid]["entity_id"]

    def test_explicit_shared_identities_not_homonyms(self):
        self.assertEqual(self.eid("religion-tamil-temples-meenakshi-amman-temple"),
                         self.eid("p41-south-temples-meenakshi-amman-temple"))
        self.assertEqual(self.eid("casual-indian-festivals-bihu"),
                         self.eid("culture-harvest-festivals-bihu"))
        self.assertNotEqual(self.eid("casual-indian-festivals-bihu"),
                            self.eid("p4-indian-dances-bihu"))
        self.assertNotEqual(self.eid("culture-scripts-tamil"),
                            self.eid("p4-indian-languages-tamil"))
        self.assertEqual(self.eid("culture-classical-dance-manipuri"),
                         self.eid("p4-indian-dances-manipuri"))
        self.assertNotEqual(self.eid("culture-classical-dance-manipuri"),
                            self.eid("p4-indian-languages-manipuri"))
        self.assertNotEqual(self.eid("p41-india-monuments-malayadipatti-shiva-cave-temple"),
                            self.eid("p41-india-monuments-malayadipatti-vishnu-cave-temple"))

    def test_alias_identity_reused_without_leaking_scope(self):
        a = "religion-tamil-temples-meenakshi-amman-temple"
        b = "p41-south-temples-meenakshi-amman-temple"
        by_member = {aid: {row["text"]: row for row in self.tables["aliases"]
                           if row["legacy_answer_id"] == aid} for aid in (a, b)}
        self.assertEqual(by_member[a]["Meenakshi Temple"]["alias_id"],
                         by_member[b]["Meenakshi Temple"]["alias_id"])
        native = "மீனாட்சி அம்மன் கோவில்"
        self.assertIn(native, by_member[b])
        self.assertNotIn(native, by_member[a])
        projected = pilot.catalog_answers(pilot.project(self.catalog, self.tables))
        self.assertNotIn(native, {row["text"] for row in projected[a][1]["aliases"]})
        self.assertIn(native, {row["text"] for row in projected[b][1]["aliases"]})

    def test_script_not_inferred_language_or_license(self):
        self.assertEqual(pilot.script_of("kollu"), "Latn")
        self.assertEqual(pilot.script_of("மீனாட்சி"), "Taml")
        self.assertEqual(pilot.script_of("తెలుగు"), "Telu")
        self.assertEqual(pilot.script_of("ಕನ್ನಡ"), "Knda")
        self.assertEqual(pilot.script_of("മലയാളം"), "Mlym")
        self.assertEqual(pilot.script_of("123"), "Zyyy")
        self.assertEqual(pilot.script_of("Tamil தமிழ்"), "Zmix")
        self.assertTrue(all(row["language"] == "und" for row in self.tables["aliases"]))
        self.assertTrue(all(not row["wikidata_qid"] for row in self.tables["entities"]))
        self.assertTrue(all(not row["license_id"] and row["license_status"] ==
                            "not_recorded_review_required" for row in self.tables["sources"]))

    def test_dropped_alias_detected(self):
        altered = deepcopy(self.tables)
        altered["aliases"].pop()
        with self.assertRaisesRegex(ValueError, "aliases.csv differs"):
            pilot.check(self.catalog, altered, self.expected)

    def test_unreviewed_alias_promotion_detected(self):
        altered = deepcopy(self.tables)
        row = next(a for a in altered["aliases"] if a["review_status"] == "pending_native_review")
        row["review_status"] = "legacy_reviewed"
        row["legacy_basis"] = "reviewed"
        with self.assertRaisesRegex(ValueError, "aliases.csv differs"):
            pilot.check(self.catalog, altered, self.expected)

    def test_misbound_alias_rejected(self):
        altered = deepcopy(self.tables)
        row = altered["aliases"][0]
        row["entity_id"] = next(e["entity_id"] for e in altered["entities"]
                                 if e["entity_id"] != row["entity_id"])
        row["alias_id"] = pilot.alias_id(row["entity_id"], row["text"])
        with self.assertRaisesRegex(ValueError, "Alias entity / membership mismatch"):
            pilot.project(self.catalog, altered)

    def test_source_edit_detected(self):
        altered = deepcopy(self.tables)
        altered["sources"][0]["url"] = "https://example.test/changed"
        with self.assertRaisesRegex(ValueError, "Pilot source metadata changed"):
            pilot.project(self.catalog, altered)

    def test_source_link_requires_matching_record(self):
        known = pilot.catalog_answers(self.catalog)
        evidence = pilot.evidence_index(pilot.DATA, known)
        link = dict(next(r for r in self.links if r["basis"] == "same_source_record"))
        link["locator"] = "invented-record"
        with self.assertRaisesRegex(ValueError, "matching item-level evidence"):
            pilot.link_map(known, evidence, [link])

    def test_no_within_question_merge(self):
        known = pilot.catalog_answers(self.catalog)
        q, a = next(iter(known.values()))
        b = next(b for b in q["answers"] if b["id"] != a["id"])
        link = dict(self.links[0], anchor_legacy_answer_id=a["id"], member_legacy_answer_id=b["id"])
        with self.assertRaisesRegex(ValueError, "within-question"):
            pilot.link_map(known, {}, [link])


if __name__ == "__main__":
    unittest.main()
