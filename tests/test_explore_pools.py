"""Regional/global Explore selection must never change daily scoring or leak scope."""
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from fastapi.testclient import TestClient
from engine.api import create_app, PREFIX
from engine.catalog import build_catalog
from engine import pools, practice, daily

DATA = Path(__file__).resolve().parents[1] / "data"
NOW = datetime(2026, 12, 28, 12, tzinfo=timezone.utc)

class ExplorePoolTests(unittest.TestCase):
    def test_pool_partition_and_api(self):
        catalog = build_catalog(DATA)
        mapping = pools.load(DATA, catalog)
        self.assertEqual(set(mapping), {q["id"] for q in catalog["questions"]})
        self.assertEqual(mapping["religion-tamil-temples"], "regional")
        self.assertEqual(mapping["p41-india-parks"], "regional")
        self.assertTrue(any(v == "shared" for v in mapping.values()))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db = root/"game.sqlite3"
            with TestClient(create_app(data_dir=DATA, rarity_db=db, reviews_db=root/"review.sqlite3",
                       sessions_db=root/"sessions.sqlite3", clock=lambda: NOW)) as client:
                auth = {"Authorization":"Bearer "+client.post(PREFIX+"/session").json()["token"]}
                planned = set(daily.planned_questions(db,catalog,NOW.date().isoformat()))
                for pool in pools.MODES:
                    expected = {q["id"] for q in catalog["questions"] if mapping[q["id"]] in (pool,"shared")} - planned
                    response = client.get(PREFIX+"/practice/themes",params={"pool":pool},headers=auth)
                    self.assertEqual(response.status_code,200)
                    cards = response.json()["themes"]
                    self.assertEqual(sum(t["question_count"] for t in cards),len(expected))
                    for theme in [None]+[t["id"] for t in cards]:
                        query = {"pool":pool}
                        if theme: query["theme"]=theme
                        response = client.get(PREFIX+"/practice/prompts",params=query,headers=auth)
                        self.assertEqual(response.status_code,200)
                        items=response.json()["questions"]
                        ids={q["question_id"] for q in items}
                        self.assertEqual(len(ids),len(items))
                        self.assertLessEqual(len(ids),7)
                        self.assertTrue(ids<=expected)
                        self.assertTrue(all(not q["ranked"] and "answers" not in q for q in items))
                        if theme:
                            self.assertTrue(all(practice.theme_for(q)==theme for q in catalog["questions"] if q["id"] in ids))
                for endpoint in ("themes","prompts"):
                    self.assertEqual(client.get(PREFIX+"/practice/"+endpoint,params={"pool":"other"},headers=auth).status_code,400)
                self.assertEqual(set(daily.planned_questions(db,catalog,NOW.date().isoformat())),planned)

if __name__ == "__main__":
    unittest.main()
