"""Music pack provenance, scope and isolation checks."""
import json
from unittest import TestCase
from unittest.mock import patch

from engine import practice
from tools.bulk_import import ROOT
from tools import bulk_music


class MusicTests(TestCase):
    def test_all_bundled_claims(self):
        root = ROOT / "docs/planning"
        pins = json.loads((root / "bulk-music-pilot.json").read_text())["sources"]
        self.assertEqual(len(pins), len(bulk_music.SCOPES) + 1)
        labels = {}
        for key in (*bulk_music.SCOPES, "highlights"):
            source, banks, counts = bulk_music.read_snapshot(root / "music-snapshots" / (key + ".csv.gz"))
            self.assertEqual(pins[source.key]["sha256"], source.sha256)
            self.assertGreater(counts["raw_rows"], 0)
            for spec, candidates in banks.items():
                names = labels.setdefault(spec.id, set())
                for row in candidates:
                    names.update((row.label, *row.aliases))
        self.assertIn("Arijit Singh", labels["bulk-music-singers"])
        self.assertIn("அனிருத்", labels["bulk-music-composers"])
        self.assertIn("EDM", labels["bulk-music-genres"])
        self.assertNotIn("BTS", labels["bulk-music-drummers"])

    def test_wrong_roles_and_partial_downloads_fail(self):
        raw = b"item,label,kind\nhttp://www.wikidata.org/entity/Q5608,Eminem,http://www.wikidata.org/entity/Q2252262\n"
        for key, data in [("singers", raw), ("rappers", raw + b"timeout"), ("genres", b"")]:
            with self.assertRaises(ValueError):
                bulk_music.parse(key, data)

    def test_genre_bank_does_not_repeat_or_leak_daily(self):
        old, new = "p4-music-genres", "bulk-music-genres"
        mapping = {old: "shared", new: "global"}
        catalog = {"questions": [{"id": old}, {"id": new}]}
        with patch.object(practice.daily, "_connect"), patch.object(practice.daily, "_load_challenge") as load:
            load.return_value = {"slots": []}
            for pool, expected in (("global", new), ("regional", old)):
                rows = practice._pool_questions(None, catalog, None, pool, mapping)
                self.assertEqual([q["id"] for q in rows], [expected])
            load.return_value = {"slots": [{"question_id": old}]}
            self.assertEqual(practice._available(None, catalog, None), [])

    def test_explore_reserves_the_base_daily_even_if_beta_rotation_differs(self):
        baseline = {"questions": [{"id": "daily"}]}
        beta = {"questions": [{"id": "daily"}, {"id": "test"}], "daily_catalog": baseline}
        with patch.object(practice.daily, "_connect"), patch.object(
                practice.daily, "_load_challenge", return_value=None), patch.object(
                practice.daily, "_planned_questions", return_value=["daily"]) as plan:
            self.assertEqual(practice._available(None, beta, None), [{"id": "test"}])
            self.assertIs(plan.call_args.args[1], baseline)
