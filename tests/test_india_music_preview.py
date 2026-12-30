import tempfile
import unittest
from pathlib import Path
from tools.india_music_preview import review_catalog,diagnose
from tools.india_food_shadow import build_shadow
from engine.match import AnswerMatcher

class MusicPreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.c=review_catalog()
    def test_counts_and_regressions(self):
        self.assertGreaterEqual(len(self.c["questions"]),40)
        self.assertLessEqual(len(self.c["questions"]),50)
        result=diagnose(self.c)
        self.assertEqual(result["known_label_checks"],result["correct_identity_matches"])
        self.assertEqual(result["false_accepts"],0)
    def test_known_and_suspect_entities(self):
        m=AnswerMatcher(self.c)
        for q,a in [("india-music-player-tabla","Zakir Hussain"),("india-music-player-sitar","Ravi Shankar"),("india-music-composer-tamil","A. R. Rahman")]:
            self.assertEqual(m.validate(q,a)["status"],"accepted")
        for q,a in [("india-music-composer-tamil","Chanakya"),("india-music-composer-hindi","Omar Khayyám")]:
            self.assertNotEqual(m.validate(q,a)["status"],"accepted")
    def test_isolated_shadow(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=build_shadow(Path(tmp)/"review",drafts=[q for q in self.c["questions"] if q["preview_status"]=="new_candidate"])
            self.assertEqual(r["unchanged_fingerprints"],172)
            self.assertFalse(r["active_import"])
