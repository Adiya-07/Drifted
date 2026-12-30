"""Combined regional review: data repairs and playable isolated API."""
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from engine import daily, practice, pools
from engine.api import create_app, PREFIX
from engine.catalog import build_catalog, question_fingerprint
from engine.match import AnswerMatcher
from tools import india_review

class RegionalReviewTests(unittest.TestCase):
    def test_repaired_review_and_scoped_playtest(self):
        live = india_review.ROOT/"data"
        baseline = build_catalog(live)
        original = {q["id"]:question_fingerprint(baseline,q) for q in baseline["questions"]}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"review"
            result = india_review.run(out)
            self.assertEqual(result["draft_questions"],175)
            self.assertEqual(result["unchanged_fingerprints"],170)
            self.assertEqual(set(result["isolated_repaired_questions"]),{"culture-mosques","p41-south-singers"})
            self.assertFalse(result["active_import"])
            for key in ("diagnostics","fresh_diagnostics"):
                self.assertEqual(result[key]["review_queue"],[])
            catalog = build_catalog(out/"data")
            mapping = pools.load(out/"data",catalog)
            byid = {q["id"]:q for q in catalog["questions"]}
            baseline_byid = {q["id"]:q for q in baseline["questions"]}
            for qid in result["isolated_repaired_questions"]:
                self.assertEqual(byid[qid]["version"],baseline_byid[qid]["version"]+1)
                self.assertTrue(daily.specialist_question(byid[qid]))
            matcher=AnswerMatcher(catalog)
            for qid,positive,negative in [
                ("india-street-food","Kaalan","raw mushroom"),
                ("india-lifestyle-bank","SBI","SBI Life Insurance"),
                ("india-films-tamil","Mankatha","The Godfather"),
                ("india-music-raga","Kalyani","Kalyani Priyadarshan"),
                ("p41-south-singers","Asal Kolaru","Kabuli Bagh Mosque"),
            ]:
                self.assertEqual(matcher.validate(qid,positive)["status"],"accepted")
                self.assertNotEqual(matcher.validate(qid,negative)["status"],"accepted")
            db=out/"build"/"game.sqlite3"
            with TestClient(create_app(data_dir=out/"data",rarity_db=db,reviews_db=out/"build"/"reviews.sqlite3",sessions_db=out/"build"/"sessions.sqlite3")) as client:
                headers={"Authorization":"Bearer "+client.post(PREFIX+"/session").json()["token"]}
                for theme in ("culture","food","geography","cinema","music","sports","lifestyle"):
                    response=client.get(PREFIX+"/practice/prompts",params={"pool":"regional","theme":theme},headers=headers)
                    self.assertEqual(response.status_code,200,response.text)
                    questions=response.json()["questions"]
                    self.assertEqual(len(questions),7)
                    for item in questions:
                        qid=item["question_id"]
                        self.assertIn(mapping[qid],("regional","shared"))
                        self.assertFalse(item["ranked"])
                        answer=byid[qid]["answers"][0]["name"]
                        checked=client.post(PREFIX+"/practice/check",json={"question_id":qid,"answer":answer},headers=headers)
                        self.assertEqual(checked.status_code,200,checked.text)
                        self.assertEqual(checked.json()["match"]["status"],"accepted")
            import sqlite3
            from contextlib import closing
            with closing(sqlite3.connect(db)) as connection:
                for table in ("rarity_votes","daily_rounds"):
                    self.assertEqual(connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0],0)
        current=build_catalog(live)
        self.assertEqual(original,{q["id"]:question_fingerprint(current,q) for q in current["questions"]})
