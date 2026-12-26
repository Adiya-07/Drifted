"""Verify the canonical Drifted page and private-data boundaries."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from engine.api import create_app


class FrontendTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.client = TestClient(create_app(
            rarity_db=root / "rarity.sqlite3", reviews_db=root / "reviews.sqlite3",
            sessions_db=root / "sessions.sqlite3"))
        self.addCleanup(self.client.close)

    def test_main_page_and_modules(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers["content-type"])
        self.assertIn("Drifted", response.text)
        self.assertIn("frontend/app.mjs", response.text)
        for name in ("style.css", "app.mjs", "result.mjs", "ocean.mjs", "world.mjs", "emblems.mjs", "journal.mjs", "specimens.mjs", "sound.mjs", "fonts/space-grotesk-regular.woff2", "fonts/space-grotesk-bold.woff2", "fonts/cormorant-garamond-bold.woff2", "fonts/space-grotesk-OFL.txt", "fonts/cormorant-garamond-OFL.txt"):
            for prefix in ("/frontend/", "/static/"):
                with self.subTest(name=name,prefix=prefix):
                    asset = self.client.get(prefix + name)
                    self.assertEqual(asset.status_code, 200)
                    if name.endswith(".mjs"):
                        self.assertIn("javascript", asset.headers["content-type"])

    def test_optional_audio_assets_and_controls(self):
        html = self.client.get("/").text
        self.assertIn('id="sound-intro"', html)
        self.assertIn('id="sound-top"', html)
        self.assertIn('aria-pressed="true"', html)
        self.assertIn("sound.mjs", self.client.get("/frontend/app.mjs").text)
        audio = self.client.get("/frontend/audio/drifted-effects.mp3")
        self.assertEqual(audio.status_code, 200)
        self.assertIn("audio", audio.headers["content-type"])
        self.assertLess(len(audio.content), 500_000)
        self.assertGreater(len(audio.content), 1000)
        self.assertEqual(self.client.get("/frontend/audio/drifted-effects.dat").status_code, 404)

    def test_design_vocabulary_and_real_controls(self):
        html=self.client.get("/").text
        for word in ("Cast off","Drop it","Skip","Practice dive","The rarer the answer, the deeper you sink."):
            self.assertIn(word,html)
        for element in ("sea","sline","q","ans","skip","report","reveal","prof","rows","sharetxt","s-journal","journal-open","journal-from-end","journal-groups","encounter-notice","s-history","s-archive","archive-open","archive-date","archive-list","archive-from-end","history-open","history-from-end","history-list","history-more"):
            self.assertIn('id="'+element+'"',html)
        for removed in ("dive-map","ladder","intro-fine"):
            self.assertNotIn('id="'+removed+'"',html)
        self.assertNotIn("CHART=",html)
        self.assertNotIn("Sounding",html)
        self.assertNotIn("hand-assigned",html)
        self.assertEqual(self.client.get("/static/assets/tea-full-sugar.webp").status_code,404)

    def test_private_files_not_served(self):
        for url in ("/static/../data", "/frontend/%2e%2e/engine/api.py",
                    "/frontend/%2e%2e/build/rarity.sqlite3", "/static/data/catalog.json"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)

    def test_frontend_does_not_embed_answers(self):
        script=self.client.get("/frontend/app.mjs").text
        self.assertIn("/api/v1",script)
        self.assertIn("/daily/answer",script.replace('"/daily/"+(skip?"pass":"answer")','"/daily/answer"'))
        self.assertNotIn("CHART=",script)
        self.assertNotIn("Coimbatore",script)
