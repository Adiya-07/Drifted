"""Source provenance, additive identity preservation and ranked isolation."""
import copy
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from engine import daily
from engine.catalog import build_catalog, question_fingerprint
from engine.match import AnswerMatcher
from tools import global_wordnet_preview as wn


class WordNetPreviewTests(unittest.TestCase):
    def test_provenance_and_collision(self):
        data = wn.read_pack()
        self.assertGreaterEqual(len(data["rows"]), 100)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"pack.json"
            corrupt = copy.deepcopy(data)
            corrupt["rows"][0]["selected"] = ["meatloaf"]
            p.write_text(json.dumps(corrupt))
            with self.assertRaisesRegex(ValueError, "no source evidence"):
                wn.read_pack(p)
        base = build_catalog(wn.ROOT/"data")
        changed = copy.deepcopy(base)
        q = next(q for q in changed["questions"] if q["id"] == "p4-breads")
        q["answers"][0]["aliases"].append({"text":"caraway seed bread","basis":"reviewed"})
        adds, held = wn.repairs(changed, data)
        self.assertTrue(any(x[0] == "p4-breads" for x in held))
        self.assertFalse(any(a["name"] == "caraway seed bread" for a in adds["p4-breads"]))

    def test_isolation_and_all_selected_spellings(self):
        base = wn.ROOT/"data"
        old = build_catalog(base)
        fingerprints = {q["id"]:question_fingerprint(old,q) for q in old["questions"]}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"review"
            r = wn.run(out)
            self.assertEqual(r["isolated_repair_answer_entries"],92)
            self.assertEqual(r["isolated_repair_aliases"],57)
            self.assertEqual(r["unchanged_fingerprints"],len(fingerprints)-8)
            self.assertGreater(r["existing_inputs_preserved"],1200)
            cat = build_catalog(out/"data")
            matcher = AnswerMatcher(cat)
            additions, _ = wn.repairs(old, wn.read_pack())
            for qid, rows in additions.items():
                for a in rows:
                    for name in [a["name"], *[v["text"] for v in a["aliases"]]]:
                        match = matcher.validate(qid,name)
                        self.assertEqual(match["status"],"accepted",(qid,name))
                        self.assertEqual(match["answer"]["id"],a["id"])
                with self.assertRaisesRegex(ValueError,"Review-only"):
                    daily.publish(out/"build/game.sqlite3", cat, daily.COMMON_DAILY_START,
                                  [qid], now=datetime(2026,12,29,12,tzinfo=timezone.utc))
            self.assertTrue(all(x[2]=="accepted" for row in r["diagnostics"].values() for x in row["positive"]))
            self.assertTrue(all(x[2]!="accepted" for row in r["diagnostics"].values() for x in row["negative"]))
            self.assertIn(wn.LICENSE,{s.get("licence_status") for s in cat["sources"].values()})
        again = build_catalog(base)
        self.assertEqual(fingerprints,{q["id"]:question_fingerprint(again,q) for q in again["questions"]})


if __name__ == "__main__":
    unittest.main()
