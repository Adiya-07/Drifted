import unittest
from tools import india_food_playtest as playtest, india_food_broad_preview as broad
from engine.catalog import build_catalog
from engine.match import AnswerMatcher

class FoodPlaytestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.preview=playtest.build_preview()

    def test_41_distinct_and_no_active_import(self):
        report=playtest.summary(self.preview)
        self.assertEqual(report["questions"],41)
        self.assertEqual(report["existing_unmodified"],16)
        self.assertEqual(report["new_candidate_prompts"],25)
        self.assertFalse(report["active_import"])
        current={q["id"]:q for q in build_catalog(playtest.ROOT/"data")["questions"]}
        for q in self.preview["questions"]:
            if q["preview_status"]=="existing_unmodified":
                self.assertEqual({k:v for k,v in q.items() if k!="preview_status"},current[q["id"]])
            else:
                self.assertNotIn(q["id"],current)

    def test_broad_banks_and_question_scope_controls(self):
        for row in broad.check_preview(broad.build_preview())["questions"]:
            self.assertGreaterEqual(row["candidate_entities"],14)
            self.assertEqual(row["known_input_regressions"],row["direct_identity_matches"])
            self.assertFalse(row["false_accepts"])

    def test_native_alias_and_unranked_preview_entry(self):
        messages=[]
        result=playtest.play(self.preview,7,9,"india-street-food",
                             input_fn=lambda _: "பானிபூரி",output_fn=messages.append)
        self.assertEqual(result,{"attempted":1,"accepted":1})
        self.assertIn("Recognized: Pani puri",messages)
        self.assertIn("not a score",messages[-1])
        result=playtest.play(self.preview,7,9,"india-traditional-drinks",
                             input_fn=lambda _: "Kingfisher beer",output_fn=messages.append)
        self.assertEqual(result,{"attempted":1,"accepted":0})

    def test_scope_boundary_and_alias_equivalence(self):
        matcher=AnswerMatcher(self.preview)
        self.assertNotEqual(matcher.validate("india-milk-sweets","Lassi")["status"],"accepted")
        self.assertEqual(matcher.validate("india-traditional-drinks","Lassi")["status"],"accepted")
        for qid,first,second in [("india-karnataka-food","Obbattu","Holige"),
                                ("india-kashmir-food","Goshtaba","Gushtaba"),
                                ("india-bengal-food","Puchka","Phuchka"),
                                ("india-potato-dishes","Alu tikki","Aloo tikki")]:
            self.assertEqual(matcher.validate(qid,first)["answer"]["id"],
                             matcher.validate(qid,second)["answer"]["id"])

    def test_shadow_api_food_practice_isolated(self):
        import tempfile
        import sqlite3
        from pathlib import Path
        from contextlib import closing
        from fastapi.testclient import TestClient
        from engine.api import create_app, PREFIX
        from tools.india_food_shadow import build_shadow
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"review"
            build_shadow(root)
            db=root/"build"/"game.sqlite3"
            with TestClient(create_app(data_dir=root/"data",rarity_db=db,
                            reviews_db=root/"build"/"reviews.sqlite3",
                            sessions_db=root/"build"/"sessions.sqlite3")) as client:
                session=client.post(PREFIX+"/session")
                self.assertEqual(session.status_code,201,session.text)
                headers={"Authorization":"Bearer "+session.json()["token"]}
                themes=client.get(PREFIX+"/practice/themes",headers=headers)
                self.assertEqual(themes.status_code,200,themes.text)
                self.assertGreaterEqual(next(t["question_count"] for t in themes.json()["themes"] if t["id"]=="food"),41)
                for question in self.preview["questions"]:
                    if question["preview_status"]!="new_candidate":
                        continue
                    response=client.post(PREFIX+"/practice/check",headers=headers,json={
                        "question_id":question["id"],"answer":question["answers"][0]["name"]})
                    self.assertEqual(response.status_code,200,response.text)
                    self.assertEqual(response.json()["match"]["status"],"accepted")
                with closing(sqlite3.connect(db)) as con:
                    for table in ("rarity_votes","daily_rounds"):
                        self.assertEqual(con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0],0)
