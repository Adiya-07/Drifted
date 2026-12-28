"""Source-specific film scope, deterministic review and nonactivation."""
import json
from pathlib import Path
import tempfile
import unittest
from engine.catalog import build_catalog
from engine.match import AnswerMatcher
from tools.india_cinema_collect import SPECS, OUT, query_for, parse_rows
from tools.india_cinema_preview import review_catalog, draft_questions, diagnose, read_source
from tools.india_food_shadow import build_shadow

class CinemaPreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=review_catalog()

    def test_counts_and_regression(self):
        new=[q for q in self.catalog["questions"] if q["preview_status"]=="new_candidate"]
        self.assertEqual(len(self.catalog["questions"]),40)
        self.assertEqual({q["id"] for q in new},set(SPECS))
        self.assertGreaterEqual(min(len(q["answers"]) for q in new),20)
        data=diagnose(self.catalog)
        self.assertEqual(data["seeded_label_regressions"],data["direct_identity_matches"])
        self.assertEqual(data["false_accepts"],0)

    def test_claim_scope_and_known_dubbing_conflicts(self):
        self.assertIn("ps:P364 wd:Q5885",query_for("india-films-tamil",60))
        self.assertIn("wdt:P31 wd:Q11424",query_for("india-films-tamil",60))
        q=query_for("india-film-director",60,["Q13897247"])
        self.assertIn("ps:P57 ?item",q)
        self.assertIn("VALUES ?film { wd:Q13897247 }",q)
        m=AnswerMatcher(self.catalog)
        for qid,label in [("india-films-tamil","Jailer"),("india-films-telugu","RRR"),
                          ("india-films-malayalam","Premalu"),("india-films-kannada","Kantara")]:
            self.assertEqual(m.validate(qid,label)["status"],"accepted")
        for label in ["Moondram Pirai","Vasantha Kokila","Sivaji"]:
            self.assertNotEqual(m.validate("india-films-telugu",label)["status"],"accepted")

    def test_hash_tampering_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m=json.loads((OUT/"summary.json").read_text())
            qid=next(iter(m["questions"]))
            m["questions"]={qid:m["questions"][qid]}
            (root/"summary.json").write_text(json.dumps(m))
            (root/(qid+".jsonl")).write_bytes((OUT/(qid+".jsonl")).read_bytes()+b"\n")
            with self.assertRaisesRegex(ValueError,"checksum"):
                list(read_source(root))

    def test_wrong_witness_rejected(self):
        row={"item":{"value":"http://www.wikidata.org/entity/Q1"},
             "evidence":{"value":"http://www.wikidata.org/entity/Q2|"+
                 "|".join(["http://www.wikidata.org/entity/statement/Q1-deadbeef"]*3)},
             "links":{"value":"1"}}
        with self.assertRaisesRegex(ValueError,"different entity"):
            parse_rows({"results":{"bindings":[row]}},"india-film-director",60)

    def test_shadow_preserves_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"review"
            drafts,_=draft_questions()
            stats=build_shadow(out,drafts=drafts)
            self.assertEqual(stats["baseline_questions"],172)
            self.assertEqual(stats["unchanged_fingerprints"],172)
            self.assertEqual(stats["draft_questions"],25)
            self.assertFalse(stats["active_import"])
            c=build_catalog(out/"data")
            sources=[v for k,v in c["sources"].items() if k.startswith("cinema-preview-source-")]
            self.assertTrue(sources)
            self.assertTrue(all(v["licence_status"]=="CC0" for v in sources))
