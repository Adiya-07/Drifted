"""Synthetic fixtures only, never evidence of player popularity."""
import json
import tempfile
import unittest
import uuid
from pathlib import Path
from engine.catalog import build_catalog, question_fingerprint
from tools.culture_playtest import summarize

DATA = Path(__file__).resolve().parents[1] / "data"


class CulturePlaytestTests(unittest.TestCase):
    def test_deduplication_versions_skips_and_no_measured_tier_under_threshold(self):
        catalog = build_catalog(DATA)
        q = next(q for q in catalog["questions"] if q["id"] == "culture-theatre")
        row = {"participant": uuid.uuid4().hex, "question_id": q["id"],
               "fingerprint": question_fingerprint(catalog, q), "raw": "Burra Katha"}
        rows = [row, row, {**row, "participant": uuid.uuid4().hex, "raw": ""},
                {**row, "participant": uuid.uuid4().hex, "raw": "xyzzy"},
                {**row, "fingerprint": "old"}]
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "fixture.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
            report = summarize(catalog, p)
        s = report["questions"][q["id"]]
        self.assertEqual((s["exposures"], s["accepted"], s["skipped"], s["unresolved"]), (3, 1, 1, 1))
        self.assertEqual((report["duplicate_rows"], report["stale_rows"]), (1, 1))
        self.assertFalse(s["enough_for_initial_estimation"])
        self.assertTrue(all(a["proposed_game_tier"] is None for a in s["answers"].values()))
