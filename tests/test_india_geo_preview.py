"""Source-bound geography review and isolated real practice API tests."""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from fastapi.testclient import TestClient

from engine.api import create_app,PREFIX
from engine.catalog import build_catalog
from engine.match import AnswerMatcher
from tools.india_geo_collect import candidate
from tools.india_geo_diagnostic import diagnose
from tools.india_geo_preview import build_preview,summary
from tools.india_geo_playtest import review_catalog
from tools.india_food_shadow import build_shadow

class IndiaGeoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.preview=build_preview()

    def test_scope_source_codes_and_no_city_station_confusion(self):
        def row(name,feature,country="IN"):
            return "\t".join(["123",name,name,"","1","1",feature.split(".")[0],feature.split(".")[1],
                              country,"","01","","","","0","","","Asia/Kolkata","2025-01-01"])
        self.assertIsNone(candidate(row("Coimbatore","P.PPL")))
        self.assertIsNone(candidate(row("Coimbatore","S.RSTN")))
        self.assertIsNone(candidate(row("Example Air Force Base","S.AIRB")))
        self.assertIsNone(candidate(row("Hoover Dam","S.DAM","US")))
        self.assertIsNone(candidate(row("Example Barrage","S.DAM")))
        self.assertEqual(candidate(row("Example Junction","S.RSTN"))[0]["question_id"],"india-railway-stations")

    def test_count_and_seeded_scope_checks(self):
        data=summary(self.preview)
        self.assertEqual(data["new_candidate_questions"],22)
        self.assertGreaterEqual(data["new_candidate_memberships"],1400)
        self.assertFalse(data["human_reviewed"])
        self.assertEqual(len(review_catalog()["questions"]),41)
        r=diagnose(self.preview)
        self.assertEqual(r["seeded_label_regressions"],r["direct_identity_matches"])
        self.assertEqual(r["false_accepts"],0)

    def test_review_aliases(self):
        m=AnswerMatcher(self.preview)
        for qid,first,second in [("india-mountains","Kanchenjunga","Kangchenjunga"),
                                 ("india-railway-stations","Coimbatore Junction","CBE"),
                                 ("india-mountain-passes","Natu La","Nathu La"),
                                 ("india-bays-gulfs","Gulf of Kachchh","Gulf of Kutch"),
                                 ("india-bridges","Rajiv Gandhi Sea Link","Bandra-Worli Sea Link")]:
            a=m.validate(qid,first);b=m.validate(qid,second)
            self.assertEqual(a["status"],"accepted",(qid,first,a))
            self.assertEqual(b["status"],"accepted",(qid,second,b))
            self.assertEqual(a["answer"]["id"],b["answer"]["id"])
        for wrong in ["Coimbatore","Bengaluru","India"]:
            self.assertNotEqual(m.validate("india-railway-stations",wrong)["status"],"accepted")

    def test_shadow_geography_unchanged_fingerprints_and_real_practice(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"review"
            data=build_shadow(root,drafts=self.preview["questions"],source_prefix="geo")
            self.assertEqual(data["baseline_questions"],172)
            self.assertEqual(data["unchanged_fingerprints"],172)
            self.assertEqual(data["draft_questions"],22)
            self.assertFalse(data["active_import"])
            c=build_catalog(root/"data")
            geonames=[v for v in c["sources"].values() if v["url"].startswith("https://www.geonames.org/")]
            self.assertTrue(geonames)
            self.assertTrue(all(s.get("licence_status")=="CC-BY-4.0" and "GeoNames" in s.get("note","") for s in geonames))
            db=root/"build"/"game.sqlite3"
            with TestClient(create_app(data_dir=root/"data",rarity_db=db,reviews_db=root/"build"/"reviews.sqlite3",
                                       sessions_db=root/"build"/"sessions.sqlite3")) as client:
                session=client.post(PREFIX+"/session")
                self.assertEqual(session.status_code,201,session.text)
                headers={"Authorization":"Bearer "+session.json()["token"]}
                themes=client.get(PREFIX+"/practice/themes",headers=headers)
                self.assertEqual(themes.status_code,200,themes.text)
                self.assertGreaterEqual(next(t["question_count"] for t in themes.json()["themes"] if t["id"]=="geography"),41)
                for q in self.preview["questions"]:
                    response=client.post(PREFIX+"/practice/check",headers=headers,json={"question_id":q["id"],"answer":q["answers"][0]["name"]})
                    self.assertEqual(response.status_code,200,response.text)
                    self.assertEqual(response.json()["match"]["status"],"accepted",q["id"])
                with closing(sqlite3.connect(db)) as con:
                    for table in ("rarity_votes","daily_rounds"):
                        self.assertEqual(con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0],0)
