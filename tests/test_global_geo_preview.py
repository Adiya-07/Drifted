"""Global Geography source validation, scoped diagnostics and isolated API."""
import json,shutil,tempfile,unittest
from datetime import datetime,timezone
from pathlib import Path
from collections import Counter
from fastapi.testclient import TestClient
from engine import daily,pools,practice
from engine.api import create_app,PREFIX
from engine.catalog import build_catalog,question_fingerprint
from engine.match import AnswerMatcher
from tools import global_geo_preview as geo

class GlobalGeographyReviewTests(unittest.TestCase):
    def test_source_pack_checksum_and_scope(self):
        drafts,summary=geo.load()
        self.assertEqual(len(drafts),36)
        self.assertGreater(summary["source_rows"],9000)
        self.assertGreater(summary["quarantine"]["colliding_alias"],0)
        queries={q["id"]:q for q in drafts}
        self.assertEqual(len(queries["global-geo-oceania"]["answers"]),14)
        self.assertEqual(len(queries["global-geo-us-states"]["answers"]),50)
        self.assertEqual(len(queries["global-geo-landlocked"]["answers"]),44)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"pack";shutil.copytree(geo.OUT,root)
            p=next(x for x in root.glob("*.json") if x.name!="manifest.json")
            p.write_bytes(p.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"digest"):geo.load(root)

    def test_catalog_matcher_controls_and_api(self):
        live=geo.ROOT/"data"; baseline=build_catalog(live)
        original={q["id"]:question_fingerprint(baseline,q) for q in baseline["questions"]}
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"review";result=geo.run(out)
            self.assertEqual(result["global_geography_questions"],40)
            self.assertEqual(result["unchanged_fingerprints"],len(original))
            self.assertFalse(result["active_import"])
            catalog=build_catalog(out/"data");mapping=pools.load(out/"data",catalog)
            questions={q["id"]:q for q in catalog["questions"]}
            ids={qid for qid in questions if qid.startswith("global-geo-")}
            self.assertEqual(len(ids),36)
            self.assertTrue(all(mapping[qid]=="global" and daily.specialist_question(questions[qid]) for qid in ids))
            for qid,fp in original.items():
                self.assertEqual(question_fingerprint(catalog,questions[qid]),fp)
            self.assertEqual(daily.default_questions(baseline,daily.COMMON_DAILY_START),daily.default_questions(catalog,daily.COMMON_DAILY_START))
            matcher=AnswerMatcher(catalog)
            count=0
            for qid in ids:
                for a in questions[qid]["answers"]:
                    for value in [a["name"]]+[v["text"] for v in a["aliases"] if v["basis"]=="reviewed"]:
                        r=matcher.validate(qid,value)
                        self.assertEqual((r["status"],r.get("answer",{}).get("id")),("accepted",a["id"]),(qid,value))
                        count+=1
            self.assertGreater(count,12000)
            fixture=json.loads((geo.ROOT/"tests/fixtures/global_geography_probes.json").read_text(encoding="utf8"))
            for key,values in fixture["positives"].items():
                for v in values:self.assertEqual(matcher.validate("global-geo-"+key,v)["status"],"accepted",(key,v))
            fresh=json.loads((geo.ROOT/"tests/fixtures/global_geography_fresh.json").read_text(encoding="utf8"))
            for key,values in fresh.items():
                for v in values:self.assertEqual(matcher.validate("global-geo-"+key,v)["status"],"accepted",(key,v))
            for key,v in fixture["negatives"].items():
                for raw in (v,"Planet Jupiter"):
                    self.assertNotEqual(matcher.validate("global-geo-"+key,raw)["status"],"accepted",(key,raw))
            self.assertNotEqual(matcher.validate("global-geo-plateaus","Iberian Peninsula")["status"],"accepted")
            self.assertNotEqual(matcher.validate("global-geo-oceania","Timor-Leste")["status"],"accepted")
            db=out/"build/game.sqlite3"
            with self.assertRaisesRegex(ValueError,"Review-only"):
                daily.publish(db,catalog,daily.COMMON_DAILY_START,["global-geo-rivers"],now=datetime(2026,12,29,12,tzinfo=timezone.utc))
            with TestClient(create_app(data_dir=out/"data",rarity_db=db,reviews_db=out/"build/reviews.sqlite3",sessions_db=out/"build/sessions.sqlite3",clock=lambda:datetime(2026,12,30,12,tzinfo=timezone.utc))) as client:
                headers={"Authorization":"Bearer "+client.post(PREFIX+"/session").json()["token"]}
                for scope in ("regional","global"):
                    r=client.get(PREFIX+"/practice/prompts",params={"theme":"geography","pool":scope},headers=headers)
                    self.assertEqual(r.status_code,200,r.text)
                    rows=r.json()["questions"];self.assertEqual(len(rows),7)
                    for q in rows:
                        qid=q["question_id"]
                        self.assertIn(mapping[qid],(scope,"shared"));self.assertFalse(q["ranked"])
                        response=client.post(PREFIX+"/practice/check",json={"question_id":qid,"answer":questions[qid]["answers"][0]["name"]},headers=headers)
                        self.assertEqual(response.status_code,200,response.text)
                        self.assertEqual(response.json()["match"]["status"],"accepted")
            import sqlite3
            from contextlib import closing
            with closing(sqlite3.connect(db)) as conn:
                for name in ("daily_rounds","rarity_votes"):
                    self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0],0)
        current=build_catalog(live)
        self.assertEqual(original,{q["id"]:question_fingerprint(current,q) for q in current["questions"]})
