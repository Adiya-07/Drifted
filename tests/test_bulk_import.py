"""Bulk import contracts: scoped evidence, deterministic identity and isolation."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from datetime import datetime, timezone
from zipfile import ZipFile

from engine import daily, pools
from engine.catalog import build_catalog, question_fingerprint
from engine.match import AnswerMatcher
from engine.api import create_app, PREFIX
from fastapi.testclient import TestClient
from tools import bulk_import as bulk


def geo_line(ident, name, ascii_name, code="PPL", alternates="", population=20000):
    return "\t".join(map(str, (ident, name, ascii_name, alternates, 1, 2, "P", code,
                               "IN", "", "01", "", "", "", population, "", "", "Asia/Kolkata", "2026-12-01")))


def geo_zip(path, rows):
    with ZipFile(path, "w") as archive:
        archive.writestr("cities15000.txt", "\n".join(rows) + "\n")
    return path


class BulkImportTests(unittest.TestCase):
    def test_scope_and_distinct_record_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = geo_zip(Path(tmp)/"source.zip", [
                geo_line(1, "Springfield", "Springfield"),
                geo_line(2, "Springfield", "Springfield", "PPLA2", "Historical,Abbrev"),
                geo_line(3, "São Paulo", "Sao Paulo"),
                geo_line(4, "Suburb", "Suburb", "PPLX"),
                geo_line(5, "Abandoned", "Abandoned", "PPLQ"),
            ])
            source, rows, stats = bulk.geonames(path)
            self.assertEqual(stats, {"raw_rows": 5, "unreviewed_alternate_names_held": 2,
                                     "out_of_scope": 2, "eligible_records": 3})
            self.assertEqual(source.sha256, hashlib.sha256(path.read_bytes()).hexdigest())
            spec = bulk.SETTLEMENTS
            result, ledger, counts = bulk.compile_question(spec, rows, {source.key: source})
            self.assertEqual(counts["canonical_answers"], 2)
            self.assertEqual(counts["duplicate_name_records"], 1)
            self.assertEqual(counts["accepted_aliases"], 1)
            self.assertEqual(len(ledger), 3)
            by_record = {row["record"]: row for row in ledger}
            self.assertEqual(by_record["1"]["answer_id"], by_record["2"]["answer_id"])
            self.assertEqual(result, bulk.compile_question(spec, reversed(rows), {source.key: source})[0])
            self.assertFalse(any(a["label"] == "Historical" for r in ledger for a in r["alias_decisions"]))
            self.assertEqual(sum(r["facts"]["unreviewed_alternate_count"] for r in ledger), 2)

    def test_alias_conflicts_never_replace_canonical(self):
        s = bulk.Source("s", "https://example.com/test", "test fixture", "CC0", "fixture", "0"*64)
        rows = [bulk.Candidate("s", "1", "Alpha", ("Beta", "Shared", "Al pha", "Alfa")),
                bulk.Candidate("s", "2", "Beta", ("Shared",)),
                bulk.Candidate("s", "3", "Delta", ("Deltah", ""))]
        draft, ledger, report = bulk.compile_question(bulk.SETTLEMENTS, rows, {"s": s})
        self.assertEqual(report["canonical_collision"], 1)
        self.assertEqual(report["multiple_owners"], 2)
        self.assertEqual(report["invalid_alias_assertions"], 1)
        matcher = AnswerMatcher({"questions": [draft]})
        qid = draft["id"]
        self.assertEqual(matcher.validate(qid, "Beta")["answer"]["name"], "Beta")
        self.assertEqual(matcher.validate(qid, "Alfa")["answer"]["name"], "Alpha")
        self.assertNotEqual(matcher.validate(qid, "Shared")["status"], "accepted")
        self.assertEqual(len(ledger), 3)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            bulk.compile_question(bulk.SETTLEMENTS, rows + rows, {"s": s})
        with self.assertRaisesRegex(ValueError, "Unknown"):
            bulk.compile_question(bulk.SETTLEMENTS, rows, {})

    def test_wordnet_spelling_not_synonym_identity(self):
        s = bulk.Source("s", "https://example.com/test", "fixture", "CC0", "fixture", "0"*64)
        rows, counts = bulk.wordnet_records(s, {
            "12345678-n": {"partOfSpeech": "n", "members": ["basket", "hamper", "basket", "Yorkshire", "bread", "ice cream"]},
            "12345679-n": {"partOfSpeech": "n", "members": ["basket", "barrel"]},
        })
        draft, ledger, metrics = bulk.compile_question(bulk.NOUNS, rows, {"s": s})
        self.assertEqual({a["name"] for a in draft["answers"]}, {"basket", "hamper", "barrel"})
        self.assertEqual(metrics["duplicate_name_records"], 1)
        self.assertEqual(counts["duplicate_members"], 1)
        self.assertEqual(len(ledger), 4)
        self.assertEqual(metrics["accepted_aliases"], 0)
        with self.assertRaisesRegex(ValueError, "Invalid WordNet"):
            bulk.wordnet_records(s, {"bad": {"partOfSpeech": "v", "members": ["something"]}})

    def test_geonames_malformed_file_and_sha_pin(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = geo_zip(root/"source.zip", [geo_line(1, "Paris", "Paris"), geo_line(1, "Madrid", "Madrid")])
            with self.assertRaisesRegex(ValueError, "duplicate GeoNames ID"):
                bulk.geonames(path)
            path = geo_zip(path, [geo_line(1, "Paris", "Paris")])
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                bulk.run(root/"out", geonames_path=path, expected={"geonames-cities15000": "0"*64})
            self.assertFalse((root/"out").exists())
            with self.assertRaisesRegex(ValueError, "fresh output"):
                bulk.run(bulk.DATA/"unsafe-bulk-output", geonames_path=path)
            self.assertFalse((bulk.DATA/"unsafe-bulk-output").exists())

    def test_large_catalog_roundtrip_and_isolated_api(self):
        # Synthetic load fixture tests scaling mechanics, not factual coverage.
        # Real independently sourced counts are documented separately.
        live = build_catalog(bulk.DATA)
        old = {q["id"]: question_fingerprint(live, q) for q in live["questions"]}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = [geo_line(i+1, f"City Fixture {i:05}", f"City Fixture {i:05}") for i in range(5000)]
            path = geo_zip(root/"source.zip", rows)
            out = root/"out"
            report = bulk.run(out, geonames_path=path)
            self.assertEqual(report["questions"][bulk.SETTLEMENTS.id]["canonical_answers"], 5000)
            self.assertEqual(report["verification"][bulk.SETTLEMENTS.id]["exact_checks"], 5000)
            self.assertFalse(report["active_import"])
            self.assertEqual(report["catalog"]["unchanged_fingerprints"], len(old))
            self.assertEqual(len((out/"bulk-evidence.jsonl").read_text(encoding="utf8").splitlines()), 5000)
            self.assertEqual(report["evidence_sha256"], hashlib.sha256((out/"bulk-evidence.jsonl").read_bytes()).hexdigest())
            preview = build_catalog(out/"data")
            qid = bulk.SETTLEMENTS.id
            question = next(q for q in preview["questions"] if q["id"] == qid)
            self.assertTrue(question["review_only"])
            self.assertEqual(pools.load(out/"data", preview)[qid], "global")
            self.assertEqual(old, {q["id"]: question_fingerprint(preview, q)
                                   for q in preview["questions"] if q["id"] in old})
            now = datetime(2026,12,30,12,tzinfo=timezone.utc)
            db = out/"build/rarity.sqlite3"
            with self.assertRaisesRegex(ValueError, "Review-only"):
                daily.publish(db, preview, daily.COMMON_DAILY_START, [qid], now=now)
            with TestClient(create_app(data_dir=out/"data", rarity_db=db,
                                      reviews_db=out/"build/reviews.sqlite3", sessions_db=out/"build/sessions.sqlite3",
                                      clock=lambda: now)) as client:
                headers = {"Authorization": "Bearer " + client.post(PREFIX+"/session").json()["token"]}
                resp = client.post(PREFIX+"/practice/check", headers=headers,
                                   json={"question_id": qid, "answer": "City Fixture 00123"})
                self.assertEqual(resp.status_code, 200, resp.text)
                self.assertEqual(resp.json()["match"]["status"], "accepted")
            with self.assertRaisesRegex(ValueError, "fresh output"):
                bulk.run(out, geonames_path=path)
        current = build_catalog(bulk.DATA)
        self.assertEqual(old, {q["id"]: question_fingerprint(current, q) for q in current["questions"]})
