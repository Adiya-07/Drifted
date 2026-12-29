"""Global everyday answer-bank source and isolation regression checks."""
import copy
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from engine import daily, pools
from engine.catalog import build_catalog, question_fingerprint
from engine.match import AnswerMatcher
from tools import global_wordnet_artifact_preview as artifacts
from tools import global_wordnet_preview as common


class WordNetArtifactPreviewTests(unittest.TestCase):
    def test_provenance_and_collision(self):
        pack = artifacts.read_pack()
        self.assertEqual(len(pack["rows"]), 485)
        self.assertEqual({r["question"] for r in pack["rows"]}, set(artifacts.ROOTS))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"corrupt.json"
            bad = copy.deepcopy(pack)
            bad["rows"][0]["path"][-1] = "00000000-n"
            path.write_text(json.dumps(bad))
            with self.assertRaisesRegex(ValueError, "evidence path"):
                artifacts.read_pack(path)
        baseline = build_catalog(artifacts.ROOT/"data")
        changed = copy.deepcopy(baseline)
        q = next(q for q in changed["questions"] if q["id"] == "p4-furniture")
        q["answers"][0]["aliases"].append({"text":"Bedframe","basis":"reviewed"})
        added, held = common.repairs(changed, pack, roots=artifacts.ROOTS)
        self.assertTrue(any(h[0] == q["id"] for h in held))
        self.assertFalse(any(a["name"] == "bedstead" for a in added[q["id"]]))

    def test_combined_food_and_everyday_preview(self):
        base = artifacts.ROOT/"data"
        original = build_catalog(base)
        original_fps = {q["id"]:question_fingerprint(original,q) for q in original["questions"]}
        with tempfile.TemporaryDirectory() as tmp:
            food = Path(tmp)/"food"
            out = Path(tmp)/"combined"
            food_report = common.run(food, base)
            report = artifacts.run(out, food/"data")
            self.assertEqual(food_report["isolated_repair_answer_entries"], 92)
            self.assertEqual(report["isolated_repair_answer_entries"], 393)
            self.assertEqual(report["isolated_repair_aliases"], 195)
            self.assertEqual(report["existing_inputs_preserved"], 1635)
            self.assertEqual(report["unchanged_fingerprints"], len(original_fps)-16)
            self.assertFalse(report["active_import"])
            cat = build_catalog(out/"data")
            matcher = AnswerMatcher(cat)
            mapping = pools.load(out/"data",cat)
            repairs, held = common.repairs(original, artifacts.read_pack(), roots=artifacts.ROOTS)
            self.assertFalse(held)
            for qid, entries in repairs.items():
                self.assertEqual(mapping[qid], "global")
                for a in entries:
                    for name in [a["name"], *[v["text"] for v in a["aliases"]]]:
                        match = matcher.validate(qid, name)
                        self.assertEqual(match["status"],"accepted",(qid,name))
                        self.assertEqual(match["answer"]["id"],a["id"])
            self.assertTrue(all(x[2]=="accepted" for row in report["diagnostics"].values() for x in row["positive"]))
            self.assertTrue(all(x[2]!="accepted" for row in report["diagnostics"].values() for x in row["negative"]))
            changed = set(common.ROOTS)|set(artifacts.ROOTS)
            for q in cat["questions"]:
                if q["id"] in changed:
                    self.assertTrue(q["review_only"])
                    self.assertTrue(daily.specialist_question(q))
                    with self.assertRaisesRegex(ValueError,"Review-only"):
                        daily.publish(out/"build/game.sqlite3", cat, daily.COMMON_DAILY_START,
                                      [q["id"]], now=datetime(2026,12,29,12,tzinfo=timezone.utc))
                else:
                    self.assertEqual(question_fingerprint(cat,q), original_fps[q["id"]])
            self.assertEqual(matcher.validate("p6-cheeses","Emmentaler")["status"],"accepted")
            self.assertIn(artifacts.SOURCE,{s["url"] for s in cat["sources"].values()})
        again = build_catalog(base)
        self.assertEqual(original_fps,{q["id"]:question_fingerprint(again,q) for q in again["questions"]})


if __name__ == "__main__":
    unittest.main()
