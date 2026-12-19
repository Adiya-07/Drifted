"""Director and soundtrack scopes, with real shared film identities."""
import unittest
from pathlib import Path

from engine.catalog import build_catalog
from engine.match import AnswerMatcher

DATA = Path(__file__).resolve().parents[1] / "data"

class CreatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(DATA)
        cls.qs = {q["id"]: q for q in cls.catalog["questions"]}
        cls.matcher = AnswerMatcher(cls.catalog)
        cls.playtest = AnswerMatcher(cls.catalog, allow_unreviewed_aliases=True)

    def accepted(self, person, title):
        result = self.matcher.validate("cinema-" + person, title)
        self.assertEqual(result["status"], "accepted", (person, title, result))
        return next(a for a in self.qs["cinema-" + person]["answers"] if a["id"] == result["answer"]["id"])

    def test_director_deep_cuts(self):
        for person, title in [
            ("mani-ratnam", "Unaroo"), ("ss-rajamouli", "Sye"),
            ("jeethu-joseph", "The Body"), ("upendra", "Omkaram"),
        ]:
            self.assertEqual(self.accepted(person, title)["credit_kinds"], ["director"])

    def test_writer_and_producer_exclusions(self):
        for person, title in [
            ("mani-ratnam", "Aasai"), ("mani-ratnam", "Dumm Dumm Dumm"),
            ("jeethu-joseph", "Lakshyam"), ("ss-rajamouli", "Baahubali: The Epic"),
            ("upendra", "H2O"),
        ]:
            self.assertNotEqual(self.playtest.validate("cinema-" + person, title)["status"], "accepted")

    def test_background_score_and_guest_song_count(self):
        for person, title, role in [
            ("sushin-shyam", "Sapthamashree Thaskaraha", "score_composer"),
            ("ravi-basrur", "Karvva", "score_composer"),
            ("anirudh-ravichander", "Naai Sekar", "song_composer"),
            ("anirudh-ravichander", "David", "song_composer"),
        ]:
            self.assertIn(role, self.accepted(person, title)["credit_kinds"])

    def test_singing_and_reused_music_do_not_count(self):
        for person, title in [
            ("anirudh-ravichander", "I"),
            ("anirudh-ravichander", "Dharala Prabhu"),
            ("sushin-shyam", "Neelakasham Pachakadal Chuvanna Bhoomi"),
        ]:
            self.assertNotEqual(self.playtest.validate("cinema-" + person, title)["status"], "accepted")

    def test_composer_original_language_filter(self):
        for person, title in [
            ("anirudh-ravichander", "Jawan"), ("ravi-basrur", "Umil"),
            ("ravi-basrur", "Ekka Saka"), ("devi-sri-prasad", "Kanguva"),
        ]:
            self.assertNotEqual(self.playtest.validate("cinema-" + person, title)["status"], "accepted")
        self.assertEqual(self.accepted("ravi-basrur", "Gargar Mandala")["languages"], ["Kannada"])
        self.assertEqual(self.accepted("devi-sri-prasad", "The Warriorr")["languages"], ["Tamil", "Telugu"])

    def test_bilingual_identity_and_distinct_productions(self):
        a = self.accepted("ss-rajamouli", "Eega")
        b = self.accepted("ss-rajamouli", "Naan Ee")
        self.assertEqual(a["film_id"], b["film_id"])
        self.assertEqual(a["languages"], ["Tamil", "Telugu"])
        for person, x, y in [
            ("mani-ratnam", "Yuva", "Aayutha Ezhuthu"),
            ("mani-ratnam", "Raavan", "Raavanan"),
            ("jeethu-joseph", "Drishyam 2", "Drushyam 2"),
        ]:
            self.assertNotEqual(self.accepted(person, x)["film_id"], self.accepted(person, y)["film_id"])

    def test_shared_ids_across_real_questions(self):
        for person1, person2, title in [
            ("rajinikanth", "mani-ratnam", "Thalapathi"),
            ("rajinikanth", "anirudh-ravichander", "Petta"),
            ("dulquer-salmaan", "sushin-shyam", "Kurup"),
            ("puneeth-rajkumar", "ravi-basrur", "Anjani Putra"),
            ("allu-arjun", "devi-sri-prasad", "Pushpa: The Rise"),
        ]:
            a, b = self.accepted(person1, title), self.accepted(person2, title)
            self.assertEqual(a["film_id"], b["film_id"])
            self.assertNotEqual(a["id"], b["id"])

    def test_regional_alias_review_modes(self):
        qid = "cinema-ss-rajamouli"
        self.assertEqual(self.playtest.validate(qid, "நான் ஈ")["status"], "accepted")
        self.assertNotEqual(self.matcher.validate(qid, "நான் ஈ")["status"], "accepted")
        self.assertEqual(self.accepted("ss-rajamouli", "Naan Ee")["name"], "Eega")

    def test_all_creator_answers_meet_scope(self):
        for question in self.qs.values():
            if not question.get("filmography"):
                continue
            spec = question["filmography"]
            for answer in question["answers"]:
                self.assertTrue(spec["start_year"] <= answer["release_year"] <= spec["end_year"])
                self.assertTrue(set(answer["credit_kinds"]) <= set(spec["credit_kinds"]))
                if spec["languages"]:
                    self.assertTrue(set(answer["languages"]) & set(spec["languages"]))

    def test_creator_candidate_review_coverage(self):
        import csv
        import json
        counts = {"anirudh-ravichander":41, "devi-sri-prasad":108,
                  "jeethu-joseph":21, "mani-ratnam":33, "ravi-basrur":10,
                  "ss-rajamouli":14, "sushin-shyam":17, "upendra":11}
        unmatched = set()
        for person, count in counts.items():
            snap = json.loads((DATA / "candidates" / (person + "-candidates.json")).read_text(encoding="utf-8"))
            self.assertEqual(snap["candidate_count"], count)
            self.assertEqual(len(snap["candidates"]), count)
            self.assertEqual(snap["credit_kinds"], self.qs["cinema-" + person]["filmography"]["credit_kinds"])
            unmatched.update((person, item["wikidata_id"]) for item in snap["candidates"]
                             if item["review_status"] == "needs_review" and not item["possible_existing_film_ids"])
        with (DATA / "creator_candidate_reviews.csv").open(encoding="utf-8", newline="") as f:
            reviews = list(csv.DictReader(f))
        self.assertEqual(len(reviews), 19)
        self.assertEqual({(r["person_id"], r["wikidata_id"]) for r in reviews}, unmatched)
        for review in reviews:
            self.assertTrue(review["evidence_url"].startswith("https://"))
            person, title = review["person_id"], review["candidate_title"]
            if review["decision"] == "reviewed_alias":
                self.assertEqual(self.accepted(person, title)["film_id"], review["film_id"])
            elif review["decision"] != "duplicate_entity":
                self.assertNotEqual(self.matcher.validate("cinema-" + person, title)["status"], "accepted")
