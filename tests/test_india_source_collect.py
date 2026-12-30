"""Source collection and staging tests: no network or production writes."""
import json
from pathlib import Path
import tempfile
import unittest

from tools import india_source_collect as src, india_food_candidates as food, india_source_review as review, india_food_preview as preview, india_food_regional_preview as regional, india_food_relations as facts, india_food_shadow as shadow, india_food_broad_preview as broad


def wd_record(qid, name, alias=None):
    return {"id": qid, "labels": {"en": {"value": name}, "ta": {"value": "கேள்வி"}},
            "aliases": {"en": [{"value": alias}]} if alias else {}}


class IndiaCollectionTests(unittest.TestCase):
    def test_food_street_preview_regressions(self):
        from engine.catalog import build_catalog
        from engine.match import AnswerMatcher
        report = preview.check_preview(preview.build_preview())
        self.assertEqual(report["candidate_entities"], 36)
        self.assertEqual(report["canonical_and_alias_regression_inputs"], report["direct_identity_matches"])
        self.assertEqual(report["false_accepts"], [])
        self.assertFalse(report["active_import"])
        matcher = AnswerMatcher(preview.build_preview())
        pani = matcher.validate(preview.QID, "Pani puri")["answer"]["id"]
        self.assertEqual(matcher.validate(preview.QID, "Gupchup")["answer"]["id"], pani)
        for form in ["Phuchka", "பானிபூரி", "पानी पूरी", "ଗୁପଚୁପ", "ಪಾನಿ ಪೂರಿ"]:
            self.assertEqual(matcher.validate(preview.QID,form)["answer"]["id"],pani)
        # The draft question is not a live catalog question.
        self.assertNotIn(preview.QID, {q["id"] for q in build_catalog(Path(__file__).resolve().parents[1]/"data")["questions"]})

    def test_regional_food_previews_and_scope(self):
        report = regional.check_preview(regional.build_preview())
        self.assertEqual(len(report["questions"]), 15)
        for row in report["questions"]:
            self.assertGreaterEqual(row["candidate_entities"], 13)
            self.assertEqual(row["known_input_regressions"], row["direct_identity_matches"])
            self.assertEqual(row["false_accepts"], [])
        self.assertFalse(report["active_import"])

    def test_broad_food_previews_and_scope(self):
        report = regional.check_preview(broad.build_preview())
        self.assertEqual(len(report["questions"]), 9)
        for row in report["questions"]:
            self.assertGreaterEqual(row["candidate_entities"], 14)
            self.assertEqual(row["known_input_regressions"], row["direct_identity_matches"])
            self.assertEqual(row["false_accepts"], [])
        self.assertFalse(report["active_import"])

    def test_relation_claims_ignore_deprecated_and_novalue(self):
        def claim(rank, snaktype="value"):
            return {"id":"Q1$fixture", "rank":rank,
                    "mainsnak":{"snaktype":snaktype,"datavalue":{"value":{"id":"Q2"}}}}
        payload={"entities":{"Q1":{"id":"Q1","claims":{"P2012":[claim("normal"),claim("deprecated"),claim("normal","novalue")]}}}}
        rows=facts.relations(payload,["Q1"])
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["relation"],"cuisine")
        self.assertEqual(rows[0]["target_id"],"wd:Q2")
        self.assertEqual(rows[0]["review_status"],"candidate_unreviewed")
        with self.assertRaises(ValueError):
            facts.relations(payload, ["Q3"])

    def test_shadow_catalog_isolated_drafts_and_fingerprints(self):
        from engine.catalog import build_catalog
        from engine.match import AnswerMatcher
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"shadow"
            result=shadow.build_shadow(out)
            self.assertEqual(result["baseline_questions"],result["unchanged_fingerprints"])
            self.assertEqual(result["draft_questions"],25)
            self.assertEqual(result["draft_answer_entries"],592)
            self.assertFalse(result["active_import"])
            self.assertEqual(list((out/"build").iterdir()),[])
            new=build_catalog(out/"data")
            old=build_catalog(shadow.DATA)
            self.assertEqual(len(new["questions"]),len(old["questions"])+25)
            matcher=AnswerMatcher(new)
            answer=matcher.validate("india-street-food","Gupchup")
            self.assertEqual(answer["status"],"accepted")
            self.assertEqual(answer["answer"]["name"],"Pani puri")
            with self.assertRaises(ValueError):
                shadow.build_shadow(out)

    def test_queries_are_bounded_and_registered(self):
        self.assertIn("LIMIT 500", src.recipe_query("food-dishes", 500))
        for recipe, limit in [("unknown", 1), ("food-dishes", 501), ("food-dishes", True)]:
            with self.assertRaises(ValueError):
                src.recipe_query(recipe, limit)

    def test_wikidata_grouping_and_multilingual_alias_collision(self):
        def fetch(endpoint, params):
            if endpoint == src.WD:
                return {"results": {"bindings": [
                    {"item": {"value": "http://www.wikidata.org/entity/Q1"}},
                    {"item": {"value": "http://www.wikidata.org/entity/Q2"}},
                    {"item": {"value": "http://www.wikidata.org/entity/Q1"}}]}}, "a"*64
            self.assertEqual(params["ids"], "Q1|Q2")
            return {"entities": {"Q1": wd_record("Q1", "One", "Shared"),
                                 "Q2": wd_record("Q2", "Two", "Shared")}}, "b"*64

        rows, report = src.collect_wikidata("culture-heritage", 5, fetch)
        self.assertEqual([x["entity_id"] for x in rows], ["wd:Q1", "wd:Q2"])
        self.assertEqual(report["exported_entities"], 2)
        self.assertEqual(report["ambiguous_keys"], 2)  # shared English and Tamil keys
        self.assertEqual(report["language_label_counts"]["ta"], 2)
        self.assertTrue(all(x["review_status"] == "candidate_unreviewed" for x in rows))
        self.assertFalse(report["exhaustive"])

    def test_invalid_entity_and_missing_label(self):
        with self.assertRaises(ValueError):
            src.parse_ids({"results": {"bindings": [{"item": {"value": "https://elsewhere.invalid/Q2"}}]}})
        rows, missing = src.entity_rows({"entities": {"Q1": {"missing": ""}}}, ["Q1"], "food-dishes")
        self.assertEqual((rows, missing), ([], ["Q1"]))
        with self.assertRaises(ValueError):
            src.entity_rows({"entities": {"Q1": wd_record("Q2", "wrong")}}, ["Q1"], "food-dishes")

    def test_gi_wrapped_cells_multiple_applications_and_serial_validation(self):
        header = ["Sl.No.", "App.No.", "Geographical Indications", "Status", "Date of Filing", "Goods", "State"]
        first = ["1", "15 & 16", "Test\nFood", "Registered", "01.01.2001", "Food Stuff", "State"]
        second = ["2", "42", "Object", "Registered", "02.02.2002", "Handicraft", "State"]
        rows = src.parse_gi_tables([(1, [[header, first]]), (2, [[header, second]])], 2)
        self.assertEqual(rows[0]["application_numbers"], ["15", "16"])
        self.assertEqual(rows[0]["canonical"], "Test Food")
        self.assertEqual(rows[1]["locator"], "PDF page 2, serial 2")
        self.assertEqual(rows[0]["source_license"], "pending_resource_review")
        with self.assertRaises(ValueError):
            src.parse_gi_tables([(1, [[header, second]])], 2)
        with self.assertRaises(ValueError):
            src.parse_gi_tables([(1, [[header, first]])], 2)

    def test_offline_dish_filter_rejects_unverified_source_id_and_skips_caribbean(self):
        def record(id, canonical, desc):
            return {"id": "wd:" + id, "canonical": canonical, "description_en": desc, "source": "Wikidata (CC0)",
                    "source_url": "https://www.wikidata.org/wiki/" + id, "category": "dishes", "verified": False,
                    "aliases_en": ["Alternate"], "native": {"ta": ["தமிழ்"]}, "romanised_unverified": {"ta": ["not imported"]}}
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "input.jsonl"
            rows = [record("Q1", "Food", "Indian dish made with lentils"),
                    record("Q2", "Food 2", "West Indian Caribbean cuisine"),
                    record("Q3", "Food 3", "French dish")]
            f.write_text("".join(json.dumps(r)+"\n" for r in rows))
            out, report = food.collect(f)
            self.assertEqual(report["input_entities"], 3)
            self.assertEqual(len(out), 1)
            self.assertIn("india-lentil-dishes", out[0]["proposed_question_ids"])
            self.assertEqual(out[0]["labels"]["ta"], "தமிழ்")
            self.assertNotIn("romanised_unverified", out[0])
            rows[0]["source_url"] = "https://wrong.invalid"
            f.write_text(json.dumps(rows[0])+"\n")
            with self.assertRaises(ValueError):
                food.collect(f)

    def test_pack_merge_identity_not_label_and_hash_integrity(self):
        a, _ = src.entity_rows({"entities": {"Q1": wd_record("Q1", "Shared")}}, ["Q1"], "culture-heritage")
        b, _ = src.entity_rows({"entities": {"Q1": wd_record("Q1", "One"), "Q2": wd_record("Q2", "Shared")}}, ["Q1","Q2"], "food-dishes")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, rows in (("one",a), ("two",b)):
                src.write_pack(root/name, rows, {"license":"CC0","exported_entities":len(rows)})
            packs = [review.load_pack(root/"one"), review.load_pack(root/"two")]
            catalog = {"questions": [{"id":"q","answers":[{"id":"a","name":"Shared","aliases":[]}]}]}
            rows, meta = review.merge(packs, catalog)
            self.assertEqual(meta["input_records"], 3)
            self.assertEqual(meta["unique_entity_ids"], 2)
            self.assertEqual(rows[0]["themes"], ["culture","food"])
            self.assertEqual(rows[1]["canonical_name_overlaps"], [{"question_id":"q","answer_id":"a"}])
            self.assertTrue(all(x["review_status"] == "candidate_unreviewed" for x in rows))
            with self.assertRaises(FileExistsError):
                src.write_pack(root/"one", a, {})
            (root/"one"/"candidates.jsonl").write_text("modified")
            with self.assertRaises(ValueError):
                review.load_pack(root/"one")


if __name__ == "__main__":
    unittest.main()
