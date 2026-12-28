import csv
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from engine.catalog import build_catalog
from engine.match import AnswerMatcher
from tools import india_geography_preview as preview
from tools.india_geography_shadow import build_shadow


class GeographyPreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = preview.build_preview()
        cls.report = preview.check_preview(cls.catalog)

    def test_inventory_and_regressions(self):
        self.assertEqual(self.report["questions"], 27)
        self.assertEqual(self.report["existing_unmodified"], 19)
        self.assertEqual(self.report["new_candidate_prompts"], 8)
        self.assertFalse(self.report["active_import"])
        self.assertFalse(self.report["ranked"])
        self.assertFalse(self.report["human_reviewed"])
        baseline = {q["id"]: q for q in build_catalog(preview.DATA)["questions"]}
        for q in self.catalog["questions"]:
            if q["preview_status"] == "existing_unmodified":
                self.assertEqual({k: v for k, v in q.items() if k != "preview_status"}, baseline[q["id"]])
            else:
                self.assertNotIn(q["id"], baseline)
                for a in q["answers"]:
                    self.assertTrue(a["source_ids"])
                    self.assertEqual(a["candidate_evidence"]["licence_status"], "review_required")
        for row in self.report["drafts"]:
            self.assertGreaterEqual(row["entries"], 20)
            self.assertEqual(row["known_input_regressions"], row["direct_identity_matches"])
            self.assertFalse(row["false_accepts"])

    def test_real_player_examples_and_scope(self):
        m = AnswerMatcher(self.catalog)
        self.assertEqual(m.validate("india-airports", "Sitra airport")["answer"]["name"], "Coimbatore International Airport")
        self.assertEqual(m.validate("india-dams", "மேட்டூர் அணை")["answer"]["name"], "Mettur Dam")
        self.assertEqual(m.validate("india-islands", "Havelock")["answer"]["id"], m.validate("india-islands", "Swaraj Dweep")["answer"]["id"])
        self.assertEqual(m.validate("india-islands", "Havlok")["status"], "confirm")
        self.assertEqual(m.validate("india-beaches", "Marina Beach")["status"], "accepted")
        for qid, value in [("india-islands", "Lakshadweep"), ("india-dams", "Stanley Reservoir"),
                           ("india-beaches", "Kochi"), ("india-seaports", "Chennai Airport")]:
            self.assertNotEqual(m.validate(qid, value)["status"], "accepted")

    def test_wrong_scope_and_duplicate_alias_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"ledger.csv"
            with preview.LEDGER.open(encoding="utf-8", newline="") as f:
                r = csv.DictReader(f)
                fields, rows = r.fieldnames, list(r)
            rows[1]["alias_candidates"] += "|Madras Port"
            with path.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fields)
                w.writeheader()
                w.writerows(rows)
            with self.assertRaisesRegex(ValueError, "Conflicting geography label"):
                preview.build_drafts(ledger=path)

    def test_combined_shadow_isolated_practice(self):
        from fastapi.testclient import TestClient
        from engine.api import create_app, PREFIX
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/"review"
            report = build_shadow(root, include_food=True)
            self.assertEqual(report["baseline_questions"], report["unchanged_fingerprints"])
            self.assertEqual(report["draft_questions"], 33)
            db = root/"build"/"rarity.sqlite3"
            with TestClient(create_app(data_dir=root/"data", rarity_db=db,
                            reviews_db=root/"build"/"reviews.sqlite3",
                            sessions_db=root/"build"/"sessions.sqlite3")) as client:
                session = client.post(PREFIX+"/session")
                self.assertEqual(session.status_code, 201, session.text)
                headers = {"Authorization": "Bearer "+session.json()["token"]}
                themes = client.get(PREFIX+"/practice/themes", headers=headers)
                self.assertEqual(themes.status_code, 200, themes.text)
                counts = {t["id"]: t["question_count"] for t in themes.json()["themes"]}
                self.assertGreaterEqual(counts["geography"], 27)
                self.assertGreaterEqual(counts["food"], 41)
                for q in self.catalog["questions"]:
                    if q["preview_status"] != "new_candidate":
                        continue
                    response = client.post(PREFIX+"/practice/check", headers=headers,
                        json={"question_id": q["id"], "answer": q["answers"][0]["name"]})
                    self.assertEqual(response.status_code, 200, response.text)
                    self.assertEqual(response.json()["match"]["status"], "accepted")
                with closing(sqlite3.connect(db)) as con:
                    for table in ("rarity_votes", "daily_rounds"):
                        self.assertEqual(con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0], 0)
