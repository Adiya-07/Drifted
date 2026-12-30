import tempfile
import unittest
from pathlib import Path
from engine.match import AnswerMatcher
from tools.india_final_preview import review_catalog,diagnose
from tools.india_food_shadow import build_shadow

class FinalThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.catalogs={k:review_catalog(k) for k in ("sports","lifestyle")}
    def test_inventory_and_labels(self):
        for theme,c in self.catalogs.items():
            self.assertEqual(len(c["questions"]),40,theme)
            self.assertEqual(len({q["id"] for q in c["questions"]}),40)
            d=diagnose(c)
            self.assertEqual(d["known_labels"],d["exact_identity"])
            self.assertEqual(d["false_accepts"],0)
    def test_common_and_wrong_inputs(self):
        sports=AnswerMatcher(self.catalogs["sports"])
        for q,raw in [("football","Sunil Chhetri"),("badminton","P. V. Sindhu"),("hockey-occupation","Dhyan Chand"),("boxing","Mary Kom")]:
            self.assertEqual(sports.validate("india-sports-"+q,raw)["status"],"accepted")
        for q,raw in [("football","Lionel Messi"),("women-cricket","Virat Kohli")]:
            self.assertNotEqual(sports.validate("india-sports-"+q,raw)["status"],"accepted")
        life=AnswerMatcher(self.catalogs["lifestyle"])
        for q,raw in [("bank","State Bank of India"),("software","Infosys"),("software","TCS"),("software","Wipro"),("airline","Air India")]:
            self.assertEqual(life.validate("india-lifestyle-"+q,raw)["status"],"accepted")
        for q,raw in [("university","Harvard University"),("mall","Smart Bazaar"),("airline","Chennai International Airport")]:
            self.assertNotEqual(life.validate("india-lifestyle-"+q,raw)["status"],"accepted")
    def test_isolated_shadow(self):
        with tempfile.TemporaryDirectory() as tmp:
            drafts=[q for c in self.catalogs.values() for q in c["questions"] if q["preview_status"]=="new_candidate"]
            r=build_shadow(Path(tmp)/"review",drafts=drafts)
            self.assertEqual(r["draft_questions"],73)
            self.assertEqual(r["unchanged_fingerprints"],172)
            self.assertFalse(r["active_import"])
