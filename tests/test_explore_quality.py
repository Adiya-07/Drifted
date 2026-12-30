import random
import unittest
from pathlib import Path
from unittest.mock import patch

from engine import estimates, explore_aliases, explore_challenges, explore_match, practice
from engine.catalog import build_catalog, question_fingerprint
from engine.match import AnswerMatcher

DATA = Path(__file__).resolve().parents[1] / "data"


def fixture(qid, names, *, suffixes=()):
    return {"id":qid,"version":1,"prompt":"Name one","category":"lifestyle",
            "suffixes":list(suffixes),"answers":[
        {"id":str(i),"name":name,"aliases":[],"source_ids":["test"]} for i,name in enumerate(names)]}


class ExploreQualityTests(unittest.TestCase):
    def test_candidate_filter_preserves_legacy_and_folds_advisory(self):
        q = fixture("places", ["Kumari River", "Kaveri River", "Bharathapuzha", "Bhavani River",
                              "Meenakshi Amman Temple","Meenakshi","Goa","Gobi","Chennai"],suffixes=("river","temple"))
        original = AnswerMatcher({"questions":[q]})
        fast = explore_match.ExploreMatcher(q)
        for raw in ("Kumari River","kavri river","kumri river","chennnai","goa","gobi","river","temple","kaveri","garden","goo"):
            old = original.validate("places",raw)
            revised = fast.validate("places",raw)
            if old["status"] != "not_found":
                self.assertEqual(old,revised,raw)
            else:
                self.assertNotEqual(revised["status"],"accepted",raw)
        self.assertEqual(fast.validate("places","kmri river")["status"],"confirm")
        # A stronger omission than the normal edit-distance rule.
        self.assertEqual(fast.validate("places","bhrthpuzh")["status"],"confirm")
        self.assertEqual(fast.validate("places","bhrthpuzh")["candidates"][0]["name"],"Bharathapuzha")

    def test_fold_collisions_ask_instead_of_accepting(self):
        q = fixture("names", ["Bharathapuzha", "Bharathapazha"])
        result = explore_match.ExploreMatcher(q).validate("names", "bhrthpzh")
        self.assertEqual(result["status"],"confirm")
        self.assertEqual({a["name"] for a in result["candidates"]},{"Bharathapuzha","Bharathapazha"})

    def test_repeated_queries_reuse_index(self):
        c = {"questions":[fixture("x",["Apple","Mango"])]}
        explore_match.attach(c)
        self.assertIs(c["_explore_matcher"]("x"),c["_explore_matcher"]("x"))

    def test_source_bound_aliases_and_challenges_leave_daily_catalog_intact(self):
        catalog = build_catalog(DATA)
        original = build_catalog(DATA)
        q = next(q for q in catalog["questions"] if q["id"] == "casual-fruits")
        before = question_fingerprint(catalog,q)
        self.assertGreater(explore_aliases.apply(catalog),20)
        self.assertNotEqual(question_fingerprint(catalog,q), before)
        self.assertEqual(question_fingerprint(original,next(item for item in original["questions"] if item["id"] == q["id"])), before)
        self.assertEqual(AnswerMatcher({"questions":[q]}).validate("casual-fruits","koyya palam")["answer"]["name"],"Guava")
        self.assertEqual(explore_aliases.apply(catalog),0)
        mapping = {q["id"]:"shared" for q in catalog["questions"]}
        mapper = explore_challenges.extend(catalog,mapping)
        challenges = [q for q in catalog["questions"] if q.get("parent_questions")]
        self.assertGreaterEqual(len(challenges),5)
        self.assertEqual(len(mapper),len(catalog["questions"]))
        for child in challenges:
            self.assertGreaterEqual(len(child["answers"]),20)
            self.assertEqual(set(estimates.for_question(child).values()),set(estimates.POINTS))
        dosa = next(q for q in challenges if q["id"]=="challenge-dosa-variety")
        result = explore_match.ExploreMatcher(dosa).validate(dosa["id"],"idli")
        self.assertNotEqual(result["status"],"accepted")

    def test_round_limits_and_conflicts(self):
        q = [{"id":str(i),"category":"lifestyle"} for i in range(8)]
        q += [{"id":"challenge","parent_questions":["0","1"],"category":"lifestyle"},
              {"id":"other","parent_questions":["1"],"category":"lifestyle"}]
        for seed in range(50):
            ids = practice.varied_questions(q,mixed=False,rng=random.Random(seed))
            self.assertEqual(len(ids),7)
            self.assertEqual(len(set(ids)&{"challenge","other"}),1)
            self.assertNotIn("1",ids)
            if "challenge" in ids:
                self.assertNotIn("0",ids)

    def test_daily_parent_reservation(self):
        q = {"questions":[{"id":"parent"},{"id":"challenge","parent_questions":["parent"]},{"id":"other"}]}
        with patch.object(practice.daily,"_load_challenge",return_value={"slots":[{"question_id":"parent"}]}), \
             patch.object(practice.daily,"_connect"):
            self.assertEqual([x["id"] for x in practice._available(None,q,None)],["other"])
