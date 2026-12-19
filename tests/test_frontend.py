"""The same-origin UI ships only public game assets."""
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
        self.assertIn("Niche", response.text)
        self.assertIn("/static/app.mjs", response.text)
        for name in ("style.css", "app.mjs", "result.mjs", "drop.mjs", "preview.mjs", "preview.html"):
            with self.subTest(name=name):
                asset = self.client.get("/static/" + name)
                self.assertEqual(asset.status_code, 200)
                if name.endswith(".mjs"):
                    self.assertIn("javascript", asset.headers["content-type"])

    def test_retired_tea_art_is_not_exposed(self):
        for name in ("tea-full-sugar", "spoon-layer"):
            self.assertEqual(self.client.get("/static/assets/" + name + ".webp").status_code, 404)
        self.assertNotIn("tea-stage", self.client.get("/").text)
        self.assertIn('id="last-result"', self.client.get("/").text)
        self.assertIn('id="result-drop"', self.client.get("/").text)
        self.assertNotIn('id="game-drop"', self.client.get("/").text)
        self.assertNotIn('id="landing-drop"', self.client.get("/").text)
        self.assertNotIn('id="tiles"', self.client.get("/").text)

    def test_private_files_not_served(self):
        for url in ("/static/../data", "/static/%2e%2e/engine/api.py",
                    "/static/%2e%2e/build/rarity.sqlite3", "/static/data/catalog.json"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)

    def test_preview_is_separate_from_game(self):
        response = self.client.get("/static/preview.html")
        self.assertEqual(response.status_code, 200)
        self.assertIn("preview.mjs", response.text)
        script = self.client.get("/static/preview.mjs").text
        self.assertNotIn("/api/", script)
        self.assertNotIn("fetch(", script)
