"""Scope, provenance and safety regressions for Wikidata film imports."""
import csv
import hashlib
from pathlib import Path
import tempfile
import unittest

from engine.catalog import build_catalog
from engine.match import AnswerMatcher
from tools import bulk_cinema as cinema, bulk_import as bulk

ENTITY = "http://www.wikidata.org/entity/"
PROP = "http://www.wikidata.org/prop/direct/"


def snapshot(root, recipe, rows):
    path = root / (recipe + ".csv")
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(cinema.RECIPES[recipe][0])
        writer.writerows(rows)
    return path


class CinemaBulkTests(unittest.TestCase):
    def test_title_homonyms_keep_source_ids_but_share_spelling(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = snapshot(Path(tmp), "films", [(ENTITY+"Q1", "The Great Movie"),
                                             (ENTITY+"Q2", "The Great Movie"),
                                             (ENTITY+"Q3", "Other Movie")])
            s, banks, counts = cinema.read_snapshot(p)
            self.assertEqual(s.sha256, hashlib.sha256(p.read_bytes()).hexdigest())
            self.assertEqual(s.licence, "CC0-1.0")
            self.assertEqual(counts["eligible_memberships"], 3)
            draft, ledger, stats = bulk.compile_question(cinema.FILM, banks[cinema.FILM], {s.key:s})
            self.assertEqual(stats["canonical_answers"], 2)
            self.assertEqual(stats["accepted_aliases"], 0)
            self.assertEqual(len(ledger), 3)
            self.assertEqual(ledger[1]["facts"]["film_type"], "Q11424")
            self.assertIn("Q1", {r["record"] for r in ledger})

    def test_genre_and_credit_scope_are_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = snapshot(root, "genres", [
                (ENTITY+"Q1","Movie One",ENTITY+"Q157443"),
                (ENTITY+"Q1","Movie One",ENTITY+"Q130232"),
                (ENTITY+"Q2","Movie Two",ENTITY+"Q200092")])
            s,b,c = cinema.read_snapshot(p)
            self.assertEqual(c["question_banks"], 4)
            self.assertEqual(len(b[cinema.FILM]), 2)
            self.assertEqual({r.label for r in b[cinema.genre_question("Q200092")]}, {"Movie Two"})
            self.assertEqual(b[cinema.genre_question("Q157443")][0].facts["genre_id"], "Q157443")
            p = snapshot(root,"credits", [
                (ENTITY+"Q501","Actor One",ENTITY+"Q1",PROP+"P161"),
                (ENTITY+"Q501","Actor One",ENTITY+"Q2",PROP+"P161"),
                (ENTITY+"Q502","Director One",ENTITY+"Q3",PROP+"P57")])
            s,b,c = cinema.read_snapshot(p)
            self.assertEqual(c["duplicate_record_rows"], 1)
            row = b[cinema.credit_question("P161")][0]
            self.assertEqual(row.facts["film_witnesses"], ["Q1","Q2"])
            self.assertEqual(row.facts["credit_property"], "P161")
            self.assertEqual(b[cinema.credit_question("P57")][0].label, "Director One")

    def test_malformed_unsupported_and_partial_results_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = snapshot(root,"genre-horror",[(ENTITY+"Q1","Movie",ENTITY+"Q157443")])
            with self.assertRaisesRegex(ValueError,"Unexpected film genre"):
                cinema.read_snapshot(p)
            p = snapshot(root,"credit-actor",[(ENTITY+"Q2","Person",ENTITY+"Q1",PROP+"P57")])
            with self.assertRaisesRegex(ValueError,"Unexpected film credit"):
                cinema.read_snapshot(p)
            p = snapshot(root,"films",[(ENTITY+"Q1","Movie"),("java.util.concurrent.TimeoutException",)])
            with self.assertRaisesRegex(ValueError,"Malformed"):
                cinema.read_snapshot(p)
            p = snapshot(root,"films",[(ENTITY+"Q1","Movie One"),(ENTITY+"Q1","Movie Two")])
            with self.assertRaisesRegex(ValueError,"Conflicting"):
                cinema.read_snapshot(p)
            p = snapshot(root,"common-films",[(ENTITY+"Q1","Unknown Seed")])
            with self.assertRaisesRegex(ValueError,"Unexpected editorial seed"):
                cinema.read_snapshot(p)
            p = snapshot(root,"films",[("Q1","Movie")])
            with self.assertRaisesRegex(ValueError,"Invalid Wikidata identifier"):
                cinema.read_snapshot(p)

    def test_isolated_preview_and_no_cross_genre_acceptance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            films = snapshot(root,"films",[(ENTITY+"Q1","Golden Horizon"),(ENTITY+"Q2","Midnight Cavern")])
            genres = snapshot(root,"genres",[(ENTITY+"Q1","Golden Horizon",ENTITY+"Q157443"),
                                              (ENTITY+"Q2","Midnight Cavern",ENTITY+"Q200092")])
            report = bulk.run(root/"out", cinema_paths=[films,genres])
            self.assertFalse(report["active_import"])
            self.assertEqual(report["catalog"]["unchanged_fingerprints"], len(build_catalog(bulk.DATA)["questions"]))
            catalog = build_catalog(root/"out"/"data")
            matcher = AnswerMatcher(catalog)
            for q in catalog["questions"]:
                if q["id"].startswith("bulk-world-film"):
                    self.assertTrue(q["review_only"])
            qid = cinema.genre_question("Q157443").id
            self.assertEqual(matcher.validate(qid,"Golden Horizon")["status"], "accepted")
            self.assertNotEqual(matcher.validate(qid,"Midnight Cavern")["status"],"accepted")
            self.assertEqual(matcher.validate(cinema.FILM.id,"Midnight Cavern")["status"],"accepted")
            with self.assertRaisesRegex(ValueError,"digest mismatch"):
                bulk.run(root/"bad", cinema_paths=[films], expected={"wikidata-cinema-films":"0"*64})


if __name__ == "__main__":
    unittest.main()
