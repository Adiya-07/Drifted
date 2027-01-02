"""Phase 12 banks must remain isolated from ranked daily and validate all inputs."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import unittest

from engine import estimates, explore_match, global_content, pools, practice
from engine.catalog import build_catalog, normalize

ROOT=Path(__file__).resolve().parents[1]

class GlobalContentTests(unittest.TestCase):
    def test_source_records_and_scope_integrity(self):
        sources, questions=global_content.load()
        self.assertEqual(set(q["category"] for q in questions),set(practice.THEME_CATEGORIES))
        self.assertTrue(all(s.get("licence") and s.get("url") and s.get("attribution") for s in sources.values()))
        self.assertEqual(len({q["prompt"] for q in questions}),len(questions))
        for q in questions:
            self.assertGreaterEqual(len(q["rows"]),12)
            labels={normalize(a[1]) for a in q["rows"]}
            self.assertEqual(len(labels),len(q["rows"]),q["id"])
            self.assertEqual(len({a[0] for a in q["rows"]}),len(labels),q["id"])
            owners={}
            for ident,name,aliases,signal in q["rows"]:
                self.assertTrue(ident and name and q["rule"]["kind"],q["id"])
                for alias in aliases:
                    key=normalize(alias)
                    self.assertNotIn(key,labels,q["id"])
                    self.assertEqual(owners.setdefault(key,ident),ident,q["id"])
                if q.get("single_word"):
                    self.assertRegex(name,r"^[a-z]+$")
                    self.assertFalse(aliases)
        self.assertGreaterEqual(Counter(q["category"] for q in questions)["gaming"],50)

    def test_overlay_preserves_ranked_catalog_and_matches(self):
        ranked=build_catalog(ROOT/"data")
        original=deepcopy(ranked)
        mapping=pools.load(ROOT/"data",ranked)
        beta=deepcopy(ranked)
        extra=global_content.extend(beta,mapping)
        self.assertEqual(ranked,original)
        self.assertEqual(mapping,pools.load(ROOT/"data",ranked))
        self.assertEqual(beta["questions"][:len(ranked["questions"])],ranked["questions"])
        self.assertEqual(set(extra),{q["id"] for q in beta["questions"]})
        added=[q for q in beta["questions"] if q["id"].startswith("global12-")]
        for q in added:
            self.assertEqual(extra[q["id"]],"shared" if q["category"] in {"nature","science"} else "global")
            self.assertEqual(len(q["answers"]),q["expected_answers"])
            if q["explore_tiers"]:
                self.assertEqual(set(estimates.for_question(q)),{a["id"] for a in q["answers"]})
        by_id={q["id"]:q for q in added}
        for key in ("global12-gaming-platforms", "global12-nature-ant"):
            self.assertEqual(set(estimates.for_question(by_id[key]).values()), set(estimates.POINTS))
        for qid,raw in [
            ("global12-language-prefix-un","unhappy"),
            ("global12-food-soup","minestrone"),
            ("global12-science-amino-acid","glycine"),
            ("global12-nature-shark","great white shark"),
            ("global12-gaming-all-video-games","Final Fantasy VII"),
        ]:
            q=by_id[qid]
            matcher=explore_match.ExploreMatcher(q)
            self.assertEqual(matcher.validate(qid,raw)["status"],"accepted",(qid,raw))
            self.assertNotEqual(matcher.validate(qid,"qzxqzxqzxqzx")["status"],"accepted",qid)
        word=by_id["global12-language-prefix-un"]
        self.assertEqual(explore_match.ExploreMatcher(word).validate(word["id"],"un-happy")["status"],"invalid_input")

if __name__=="__main__":
    unittest.main()
