from copy import deepcopy
from unittest import TestCase

from engine import everyday, estimates, explore_titles as titles, explore_review, casual_global
from engine.explore_match import ExploreMatcher
from tools import blind_recall


def question(key, *names):
    answers = [dict(id=f"{key}-{i}", name=name, aliases=[], source_ids=["base"])
               for i, name in enumerate(names)]
    return dict(id=key, prompt="Example", version=1, source_ids=["base"], answers=answers,
                expanded_beta=True, explore_tiers={a["id"]: "common" for a in answers})


class SharedRecognition(TestCase):
    def test_no_cross_genre_or_automatic_sequel(self):
        racing = "global12-gaming-gaming-racing"
        puzzle = "global12-gaming-gaming-puzzle"
        c = dict(questions=[question(k, "Example") for k in (racing, puzzle, titles.GAMES,
                                                              titles.FILMS, titles.ANIMATION)],
                 sources={"base": {}})
        explore_review.apply(c)
        games = {q["id"]: ExploreMatcher(q) for q in c["questions"]}
        for key in [racing, titles.GAMES]:
            for guess in ["Forza", "Asphalt"]:
                result = games[key].validate(key, guess)
                self.assertEqual(result["status"], "ambiguous")
                self.assertNotIn("answer", result)
            self.assertEqual(games[key].validate(key, "Danger Drive")["status"], "accepted")
            self.assertNotEqual(games[key].validate(key, "Forza Horizon 83")["status"], "accepted")
        self.assertNotEqual(games[puzzle].validate(puzzle, "Danger Drive")["status"], "accepted")
        for key in (titles.ANIMATION, titles.FILMS):
            self.assertEqual(games[key].validate(key, "One Piece Movie Red")["answer"]["name"],
                             "One Piece Film: Red")
            self.assertEqual(games[key].validate(key, "Doraemon films")["status"], "ambiguous")

    def test_inheritance_collision_preserves_parents_and_child_tiers(self):
        parent = question(titles.GAMES, "Existing")
        child = question("sample", "Title A", "Title B", "Title C")
        for a, label in zip(child["answers"], ["same", "same", "Existing"]):
            a["aliases"].append(dict(text=label, basis="reviewed"))
        before = deepcopy(parent)
        revised = titles.inherit(parent, [child])
        self.assertEqual(parent, before)
        matcher = ExploreMatcher(revised)
        self.assertNotEqual(matcher.validate(titles.GAMES, "same")["status"], "accepted")
        self.assertEqual(matcher.validate(titles.GAMES, "Existing")["answer"]["name"], "Existing")
        self.assertEqual(list(estimates.for_question(revised).values()), ["common", "rare", "rare", "rare"])
        self.assertEqual(titles.inherit(revised, [child]), revised)

    def test_collections_require_compatible_nouns(self):
        for topic, good, bad in [
            ("under-bed", "a pair of brown sandals", "a pair of blankets"),
            ("decoration", "a bunch of purple balloons", "a bunch of chairs"),
            ("pocket", "a pack of tissues", "a photo of tissues"),
            ("lost", "my pair of wireless earphones", "a pair of wireless books"),
        ]:
            key = "everyday-" + topic
            m = ExploreMatcher(everyday.compile_question(key, everyday.banks()[key], "2027-01-02"))
            self.assertEqual(m.validate(key, good)["status"], "accepted", good)
            for phrase in (bad, "not " + good, "a picture of " + good):
                self.assertNotEqual(m.validate(key, phrase)["status"], "accepted", phrase)

    def test_volunteer_export_excludes_answers_and_paused_prompts(self):
        self.assertEqual(len(set(blind_recall.FOCUS)), 14)
        self.assertTrue(explore_review.PAUSED.isdisjoint(blind_recall.FOCUS))
        c = dict(questions=[question(k, "SecretLabel") for k in blind_recall.FOCUS],
                 sources={"base": {}})
        text = blind_recall.render(c)
        self.assertNotIn("SecretLabel", text)
        self.assertNotIn("explore_tiers", text)
        for k in blind_recall.FOCUS:
            self.assertIn(casual_global.MENU[k][2], text)
