"""Sports claim filters, ambiguous names, alias safety and pinned snapshots."""
import csv
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from engine.match import AnswerMatcher
from tools import bulk_import as bulk, bulk_sports as sports

URI = "http://www.wikidata.org/entity/"


class SportsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def fixture(self, name, rows):
        p = self.root / (name + ".csv")
        with p.open("w", encoding="utf8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["item", "label", "kind"])
            for item, label, target in rows:
                w.writerow([URI+item, label, URI+target])
        return p

    def test_scope_repeats_conflicts_and_aliases(self):
        path = self.fixture("cricket-teams", [
            ("Q1292535", "Chennai Super Kings", "Q17376093"),
            ("Q1292535", "Chennai Super Kings", "Q17376093"),
            ("Q31", "First Team", "Q17376093"),
            ("Q31", "Unrelated Team", "Q17376093")])
        source, banks, stats = sports.read_snapshot(path)
        self.assertEqual(stats["held_conflicts"], 1)
        self.assertEqual(stats["eligible_entities"], 1)
        self.assertEqual(list(banks), [sports.question("cricket-teams")])
        spec = sports.question("cricket-teams")
        draft, ledger, _ = bulk.compile_question(spec, banks[spec], {source.key:source})
        self.assertEqual(ledger[0]["facts"]["target"], "Q17376093")
        self.assertEqual(AnswerMatcher({"questions":[draft]}).validate(spec.id,"CSK")["status"],"accepted")
        gz = path.with_suffix(".csv.gz")
        gz.write_bytes(gzip.compress(path.read_bytes()))
        self.assertEqual(sports.read_snapshot(gz)[0].sha256, source.sha256)

    def test_invalid_claims_and_truncated_results(self):
        for key, kind in [("tennis","Q937857"), ("highlights","Q34542827"),
                          ("football-extra","Q5")]:
            with self.assertRaisesRegex(ValueError,"Unexpected sports claim"):
                sports.read_snapshot(self.fixture(key,[("Q42","Test Player",kind)]))
        path = self.fixture("clubs",[("Q4","Test Club","Q476028")])
        with path.open("a") as out:
            out.write("java.util.concurrent.TimeoutException\n")
        with self.assertRaisesRegex(ValueError,"Malformed"):
            sports.read_snapshot(path)

    def test_player_scope_does_not_leak(self):
        path = self.fixture("tennis",[("Q1426","Roger Federer","Q10833314")])
        report = bulk.run(self.root/"preview",sports_paths=[path])
        self.assertEqual(set(report["questions"]),{"bulk-sports-tennis","bulk-sports-players"})
        self.assertFalse(report["active_import"])
        self.assertEqual(report["verification"]["bulk-sports-tennis"]["exact_checks"],2)
        self.assertEqual(report["catalog"]["unchanged_fingerprints"],report["catalog"]["baseline_questions"])

    def test_pinned_pack_and_known_inputs(self):
        root = Path(__file__).resolve().parents[1]/"docs/planning"
        manifest = json.loads((root/"bulk-sports-pilot.json").read_text(encoding="utf8"))
        names = {}
        for key in sports.RECIPES:
            source, banks, stats = sports.read_snapshot(root/"sports-snapshots"/(key+".csv.gz"))
            self.assertEqual(source.sha256,manifest["sources"][source.key]["sha256"])
            self.assertEqual(stats["raw_rows"],manifest["source_counts"][source.key]["raw_rows"])
            for spec, rows in banks.items():
                for row in rows:
                    names.setdefault(spec.id,set()).update((row.label,*row.aliases))
        for key, label in [("players","Lionel Messi"),("cricketers","Virat Kohli"),
                           ("leagues","NBA"),("events","FIFA World Cup"),
                           ("footballers","Kylian Mbappé"),("clubs","Real Madrid"),
                           ("cricket-teams","CSK"),("tennis","Serena Williams")]:
            self.assertIn(label,names["bulk-sports-"+key])
        self.assertNotIn("Neymar Mbappé",names["bulk-sports-footballers"])
