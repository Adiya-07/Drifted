"""Isolated Explore review, answer identity, negative matching and audit gates."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from engine import casual_global, everyday, estimates, explore_review as review
from engine.explore_match import ExploreMatcher
from engine.catalog import normalize
from tools.answer_reliability import DEFAULT, evaluate, read_cases


def seed(key):
    return dict(id=key, prompt="Name a game.", version=1, source_ids=["base"],
                answers=[dict(id="x", name="Test title", source_ids=["base"], aliases=[])],
                explore_tiers={"x": "rare"}, expanded_beta=True)


class Phase15Tests(TestCase):
    def test_alias_conflict_leaves_original_catalog_intact(self):
        q = seed("global12-gaming-all-video-games")
        q["answers"][0]["aliases"].append(dict(text="CSGO", basis="reviewed"))
        c = dict(questions=[q], sources={"base": {}})
        old = deepcopy(c)
        with self.assertRaisesRegex(ValueError, "Conflicting review alias"):
            review.apply(c)
        self.assertEqual(c, old)

    def test_scoped_titles(self):
        ids = ["global12-" + s for s in ("cinema-cinema-animation", "gaming-all-video-games",
                                          "gaming-gaming-racing", "gaming-gaming-platform-android")]
        c = dict(questions=list(map(seed, ids)), sources={"base": {}})
        review.apply(c)
        movie, game, race, android = c["questions"]

        def resolve(q, text):
            result = ExploreMatcher(q).validate(q["id"], text)
            return result.get("answer", {}).get("name")

        self.assertEqual(resolve(movie, "Frozen 2"), "Frozen II")
        self.assertEqual(resolve(movie, "My Neighbour Totoro"), "My Neighbor Totoro")
        self.assertIsNone(resolve(movie, "Toy Story 73"))
        self.assertEqual(resolve(game, "CSGO"), "Counter-Strike: Global Offensive")
        self.assertEqual(resolve(game, "cs2"), "Counter-Strike 2")
        self.assertEqual(resolve(android, "BGMI"), "Battlegrounds Mobile India")
        self.assertEqual(resolve(race, "FH5"), "Forza Horizon 5")
        self.assertIsNone(resolve(race, "BGMI"))
        self.assertIsNone(resolve(android, "GTA 5"))
        for q in c["questions"]:
            t = estimates.for_question(q)
            self.assertEqual(t["x"], "rare")
            self.assertEqual(t.keys(), {a["id"] for a in q["answers"]})

    def test_context(self):
        for key, raw, expected in (
            ("under-bed", "a small red toy car", "Toy car"),
            ("lost", "my wireless earbuds", "Earbuds"),
            ("decoration", "some fresh flowers", "Flower"),
            ("paper", "some fresh flowers", None),
            ("glass", "plastic bottle", None),
            ("under-bed", "a toy car factory", None),
            ("under-bed", "not a toy car", None),
            ("lost", "wireless glasses", None),
        ):
            qid = "everyday-" + key
            q = everyday.compile_question(qid, everyday.banks()[qid], "2027-01-02")
            result = ExploreMatcher(q).validate(qid, raw)
            self.assertEqual(result.get("answer", {}).get("name"), expected)
            if raw.startswith("not "):
                self.assertNotIn("candidates", result)

    def test_rotation_and_fixture(self):
        self.assertTrue(review.PAUSED.isdisjoint(casual_global.MENU))
        parent = "india-lifestyle-business-school"
        self.assertIn(parent, review.PAUSED)
        self.assertEqual(review.active([dict(id=parent), dict(id="child", parent_questions=[parent]),
                                        dict(id="other")]), [dict(id="other")])
        scope = set(line.split("\t")[0] for line in DEFAULT.read_text().splitlines()[1:])
        self.assertEqual(len(scope), 610)
        self.assertTrue(review.PAUSED <= scope)
        self.assertTrue(casual_global.MENU.keys() <= scope)
        cases = read_cases(DEFAULT, scope)
        self.assertEqual(cases.keys(), scope)
        diagnostic = read_cases(DEFAULT.with_name("phase15_diagnostic.tsv"), scope)
        for key, probes in diagnostic.items():
            known = {normalize(raw) for _, raw, _ in cases[key]}
            self.assertTrue(known.isdisjoint(normalize(raw) for _, raw, _ in probes))

    def test_gate_requires_identity_and_full_coverage(self):
        q = seed("example")
        ok = [("obvious", "Test title", "Test title"), ("valid", "A test", "Test title"),
              ("invalid", "other", "")]
        q["answers"][0]["aliases"].append(dict(text="A test", basis="reviewed"))
        self.assertTrue(evaluate({"example": q}, {"example": ok})["numeric_targets_met"])
        for cases in (ok[:2], ok[1:], [("obvious", "Test title", "wrong"), *ok[1:]],
                      [*ok[:2], ("invalid", "Test title", "")]):
            self.assertFalse(evaluate({"example": q}, {"example": cases})["numeric_targets_met"])
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.tsv"
            path.write_text("question\tkind\tguess\texpected\nexample\tobvious\tA\tA\nexample\tvalid\ta\tA\n")
            with self.assertRaises(ValueError):
                read_cases(path, {"example"})
