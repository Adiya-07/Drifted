"""Official-source cultural additions: identity, scope and snapshot safeguards."""
import csv
import unittest
from pathlib import Path

from engine import daily, estimates, practice
from engine.catalog import build_catalog
from engine.match import AnswerMatcher

DATA = Path(__file__).resolve().parents[1] / "data"

class CultureSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(DATA)
        cls.q = {q["id"]: q for q in cls.catalog["questions"]}
        cls.matcher = AnswerMatcher(cls.catalog)

    def test_source_ledger_and_exact_identity(self):
        with (DATA / "candidates" / "phase77-official-culture-reviews.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 1274)
        for row in rows:
            with self.subTest(question=row["question_id"], text=row["text"]):
                q = self.q[row["question_id"]]
                self.assertIn(row["source_id"], q["source_ids"])
                result = self.matcher.validate(q["id"], row["text"])
                self.assertEqual(result["status"], "accepted")
                self.assertEqual(result["answer"]["id"], row["answer_id"])
                self.assertIn(row["answer_id"], estimates.for_question(q))

    def test_regional_and_alternate_names(self):
        for qid, raw, canonical in [
            ("p4-indian-languages", "Thamizh mozhi", "Tamil"),
            ("p4-indian-languages", "Lambani", "Lambadi"),
            ("p4-indian-languages", "Kokbarak", "Kokborok"),
            ("p4-indian-languages", "Saurashtra", "Sourashtra"),
            ("religion-tamil-temples", "Tirumuruganpoondi Temple", "Tirumuruganpoondi Muruganatha Temple"),
            ("p41-south-temples", "Chintalarayaswami Temple", "Chintalarayaswami Temple Tadipatri"),
            ("p42-south-forts", "Kalaburagi Fort", "Gulbarga Fort"),
            ("p42-south-crafts", "Bhavani jamakalam", "Bhavani jamakkalam"),
            ("p41-south-sarees", "Thirubuvanam pattu", "Thirubuvanam silk saree"),
            ("culture-indian-painting", "Mithila painting", "Madhubani"),
            ("culture-indian-embroidery", "Chikan work", "Chikankari"),
            ("culture-indian-pottery", "Bankura horse", "Bankura Panchmura terracotta"),
            ("culture-indian-palaces", "Amba Vilas Palace", "Mysore Palace"),
            ("culture-indian-buddhist-sites", "Nalanda", "Nalanda ruins"),
            ("culture-indian-rock-cut-caves", "Udayagiri Caves Odisha", "Udayagiri and Khandagiri Caves Odisha"),
        ]:
            with self.subTest(question=qid, text=raw):
                result = self.matcher.validate(qid, raw)
                self.assertEqual(result["status"], "accepted")
                self.assertEqual(result["answer"]["name"], canonical)
                direct = self.matcher.validate(qid, canonical)
                self.assertEqual(direct["answer"]["id"], result["answer"]["id"])

    def test_typos_require_confirmation_and_wrong_scope_is_not_accepted(self):
        for qid, raw, canonical in [
            ("religion-tamil-temples", "meenachi amman temple", "Meenakshi Amman Temple"),
            ("culture-indian-painting", "Madhubni", "Madhubani"),
            ("culture-indian-embroidery", "chikankri", "Chikankari"),
            ("culture-indian-palaces", "Mysor Palace", "Mysore Palace"),
            ("culture-indian-rock-cut-caves", "Ellra caves", "Ellora Caves"),
        ]:
            result = self.matcher.validate(qid, raw)
            self.assertEqual(result["status"], "confirm", (qid, raw, result))
            self.assertEqual(result["candidates"][0]["name"], canonical)
        for qid, raw in [
            ("p4-indian-languages", "language"),
            ("p42-south-forts", "Red Fort"),
            ("religion-tamil-temples", "Taj Mahal"),
            ("culture-indian-pottery", "plastic"),
            ("culture-indian-buddhist-sites", "Angkor Wat"),
            ("culture-indian-painting", "Pablo Picasso"),
            ("culture-indian-embroidery", "denim"),
            ("culture-indian-palaces", "Buckingham Palace"),
            ("culture-indian-rock-cut-caves", "Eiffel Tower"),
            ("p41-south-sarees", "jeans"),
        ]:
            self.assertNotEqual(self.matcher.validate(qid, raw)["status"], "accepted", (qid, raw))

    def test_obvious_answer_gap_regressions(self):
        # These player-like probes were originally run against the first PR
        # revision, and exposed missing entities. They are regressions now,
        # not a held-out coverage estimate.
        probes = {
            "culture-indian-palaces": ["Bangalore Palace", "City Palace Jaipur", "Umaid Bhawan Palace", "Laxmi Vilas Palace", "Falaknuma Palace", "Chowmahalla Palace", "Thirumalai Nayakkar Mahal", "Mysore Palace", "Hawa Mahal", "Rambagh Palace"],
            "culture-indian-buddhist-sites": ["Tawang Monastery", "Rumtek Monastery", "Vishwa Shanti Stupa Rajgir", "Shanti Stupa Leh", "Kushinagar", "Sarnath", "Nalanda", "Vikramshila", "Dhauligiri", "Bodh Gaya"],
            "culture-indian-rock-cut-caves": ["Ajanta", "Ellora", "Elephanta", "Kanheri", "Badami", "Sittanavasal", "Undavalli", "Udayagiri Caves Odisha", "Bhaja Caves", "Karla Caves"],
            "culture-indian-painting": ["Madhubani", "Warli", "Kalamkari", "Gond", "Pattachitra", "Tanjore painting", "Pichwai", "Phad painting", "Kalighat painting", "Pahari painting"],
            "culture-indian-embroidery": ["Chikankari", "Phulkari", "Kantha", "Kasuti", "Zardozi", "Aari embroidery", "Toda embroidery", "Kashida", "Kutch embroidery", "Pipli applique"],
            "culture-indian-pottery": ["Jaipur blue pottery", "Khurja pottery", "Manamadurai pottery", "Nizamabad black pottery", "Bankura terracotta", "Villianur terracotta", "Longpi pottery", "Molela terracotta", "Gorakhpur terracotta"],
        }
        for qid, inputs in probes.items():
            for raw in inputs:
                with self.subTest(question=qid, text=raw):
                    result = self.matcher.validate(qid, raw)
                    self.assertEqual(result["status"], "accepted")
        # The named City Palaces and the two Nayak palaces are distinct.
        for a, b in [("City Palace Jaipur", "Udaipur City Palace"),
                     ("Thirumalai Nayakkar Mahal", "Tirumal Nayak's Palace Srivilliputhur")]:
            self.assertNotEqual(self.matcher.validate("culture-indian-palaces", a)["answer"]["id"],
                                self.matcher.validate("culture-indian-palaces", b)["answer"]["id"])

    def test_cultural_explore_growth_does_not_change_daily_pool(self):
        culture = [q for q in self.q.values() if practice.theme_for(q) == "culture"]
        self.assertEqual(len(culture), 40)
        self.assertEqual(sum(len(q["answers"]) for q in culture), 2045)
        new = [q for q in culture if q["id"].startswith("culture-indian-")]
        self.assertEqual(len(new), 6)
        for q in new:
            self.assertIsNone(daily.round_pool(q))
            self.assertEqual(set(estimates.for_question(q).values()),
                             {"common", "familiar", "rare", "deep_cut", "kodi"})
