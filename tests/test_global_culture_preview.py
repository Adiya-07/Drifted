"""World Culture: provenance, exact alias identity, isolation and API gates."""
import json
import shutil
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from fastapi.testclient import TestClient
from engine import daily, pools, practice
from engine.api import create_app, PREFIX
from engine.catalog import build_catalog, question_fingerprint
from engine.match import AnswerMatcher
from tools import global_culture_preview as culture

class WorldCulturePreviewTests(unittest.TestCase):
    def test_source_pack_integrity(self):
        drafts, info = culture.read_pack()
        self.assertEqual(len(drafts), 40)
        self.assertGreater(info["source_rows"], 6000)
        self.assertGreater(info["repair_memberships"], 50)
        self.assertGreater(info["quarantined"]["out_of_scope_or_unclear_name"], 0)
        self.assertTrue(all(len(q["answers"]) >= 15 for q in drafts))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"pack"
            shutil.copytree(culture.OUT,path)
            file=path/"languages.json"
            file.write_bytes(file.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"digest"):culture.read_pack(path)

    def test_identity_editorial_and_api(self):
        base = culture.ROOT/"data"
        baseline=build_catalog(base)
        original={q["id"]:question_fingerprint(baseline,q) for q in baseline["questions"]}
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"review"
            info=culture.run(out)
            self.assertEqual(info["world_culture_questions"],40)
            self.assertEqual(info["unchanged_fingerprints"],len(original))
            self.assertFalse(info["active_import"])
            cat=build_catalog(out/"data");mapping=pools.load(out/"data",cat)
            questions={q["id"]:q for q in cat["questions"]}
            ids={q for q in questions if q.startswith("global-culture-")}
            self.assertEqual(len(ids),40)
            self.assertTrue(all(mapping[q]=="global" and daily.specialist_question(questions[q]) for q in ids))
            for q,fp in original.items():self.assertEqual(question_fingerprint(cat,questions[q]),fp)
            self.assertEqual(daily.default_questions(baseline,daily.COMMON_DAILY_START),daily.default_questions(cat,daily.COMMON_DAILY_START))
            matcher=AnswerMatcher(cat);checks=0
            for q in ids:
                for a in questions[q]["answers"]:
                    for name in [a["name"]]+[v["text"] for v in a["aliases"] if v["basis"]=="reviewed"]:
                        r=matcher.validate(q,name)
                        self.assertEqual((r["status"],r.get("answer",{}).get("id")),("accepted",a["id"]),(q,name))
                        checks+=1
            self.assertGreater(checks,9000)
            fixture=json.loads((culture.ROOT/"tests/fixtures/global_culture_editorial.json").read_text(encoding="utf8"))
            for q in ids:
                positive,negative=fixture[q.removeprefix("global-culture-")]
                for v in positive:self.assertEqual(matcher.validate(q,v)["status"],"accepted",(q,v))
                for v in [*negative,"Planet Jupiter"]:self.assertNotEqual(matcher.validate(q,v)["status"],"accepted",(q,v))
            former_holdout=json.loads((culture.ROOT/"tests/fixtures/global_culture_fresh.json").read_text(encoding="utf8"))
            for key,vals in former_holdout.items():
                for v in vals:self.assertEqual(matcher.validate("global-culture-"+key,v)["status"],"accepted",(key,v))
            self.assertEqual(info["diagnostics"]["holdout"]["total"],40)
            self.assertFalse(info["diagnostics"]["holdout"]["repaired_regression"])
            for k,v in [("mosques","Temple Mount"),("mosques","Dome of the Rock"),("language-families","Persian"),
                        ("religious-holidays","ancient Olympic Games"),("architecture","cubism"),("art-movements","rapping")]:
                self.assertNotEqual(matcher.validate("global-culture-"+k,v)["status"],"accepted",(k,v))
            db=out/"build/game.sqlite3"
            with self.assertRaisesRegex(ValueError,"Review-only"):
                daily.publish(db,cat,daily.COMMON_DAILY_START,["global-culture-languages"],now=datetime(2026,12,29,12,tzinfo=timezone.utc))
            with TestClient(create_app(data_dir=out/"data",rarity_db=db,reviews_db=out/"build/reviews.sqlite3",sessions_db=out/"build/sessions.sqlite3",clock=lambda:datetime(2026,12,30,12,tzinfo=timezone.utc))) as client:
                headers={"Authorization":"Bearer "+client.post(PREFIX+"/session").json()["token"]}
                for scope in ("regional","global"):
                    r=client.get(PREFIX+"/practice/prompts",params={"theme":"culture","pool":scope},headers=headers)
                    self.assertEqual(r.status_code,200,r.text)
                    rows=r.json()["questions"];self.assertEqual(len(rows),7)
                    for q in rows:
                        qid=q["question_id"]
                        self.assertEqual(mapping[qid],scope)
                        self.assertFalse(q["ranked"])
                        answer=questions[qid]["answers"][0]["name"]
                        resp=client.post(PREFIX+"/practice/check",json={"question_id":qid,"answer":answer},headers=headers)
                        self.assertEqual(resp.status_code,200,resp.text)
                        self.assertEqual(resp.json()["match"]["status"],"accepted")
            import sqlite3
            from contextlib import closing
            with closing(sqlite3.connect(db)) as conn:
                for table in ("daily_rounds","rarity_votes"):
                    self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0],0)
        current=build_catalog(base)
        self.assertEqual(original,{q["id"]:question_fingerprint(current,q) for q in current["questions"]})

if __name__=="__main__":unittest.main()
