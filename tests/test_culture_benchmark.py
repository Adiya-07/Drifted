"""Regression guard for the Phase 8.1 culture pilot."""
from copy import deepcopy
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from engine import archive, daily
from engine.catalog import build_catalog, normalize
from engine.match import AnswerMatcher
from tools import archive_audit, culture_benchmark as bench
from tools.culture_playtest import culture_questions


class CultureBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(bench.DATA)
        cls.rows, cls.meta = bench.load_baseline()
        cls.matcher = AnswerMatcher(cls.catalog)

    def test_frozen_inventory_complete(self):
        self.assertEqual(self.meta["question_count"], 40)
        self.assertEqual(self.meta["canonical_entries"], 2045)
        self.assertEqual(self.meta["alias_entries"], 1897)
        self.assertEqual(self.meta["player_log_rows"], 0)
        self.assertEqual(len(self.rows), 4642)
        self.assertEqual(len({r["question_id"] for r in self.rows}), 40)
        # The original input inventory must cover every canonical and alias.
        # This check is intentionally strict until the migration is reviewed.
        current = {(r["question_id"], r["raw"]) for r in bench.inputs_for(self.catalog)}
        self.assertEqual(current, {(r["question_id"], r["raw"]) for r in self.rows})
        self.assertEqual(sum(r["expected"] is not None for r in self.rows), 228)
        for row in self.rows:
            self.assertEqual(row["known_wrong"],
                             bench.expectation_met(row["expected"], row["observed"]) is False)

    def test_frozen_behaviour(self):
        report = bench.compare(self.rows, self.matcher)
        self.assertFalse(report["changes"], json.dumps(report["changes"][:10], ensure_ascii=True))
        self.assertEqual(report["labelled_controls"]["expectations_met"], 227)
        self.assertEqual(report["labelled_controls"].get("false_accept", 0), 0)
        self.assertEqual([(g["question_id"], g["raw"]) for g in report["unmet_expectations"]],
                         [("culture-mosques", "Kabuli Bagh Mosque Panipat")])

    def test_deliberately_broken_matcher_is_detected(self):
        broken = AnswerMatcher(self.catalog)
        qid, raw = "religion-tamil-temples", "Meenakshi Amman Temple"
        # Actual index mutation: remove the canonical lookup, recreating a
        # lost-answer migration bug. No frozen file is modified.
        del broken.index[qid][normalize(raw)]
        rows = [r for r in self.rows if r["question_id"] == qid and r["raw"] == raw]
        self.assertEqual(len(rows), 1)
        report = bench.compare(rows, broken)
        self.assertEqual(report["change_counts"], {"newly_rejected": 1})
        self.assertEqual(report["labelled_controls"]["expectations_unmet"], 1)

    def test_change_categories(self):
        accepted = {"stage": "exact", "answer_id": "a"}
        other = {"stage": "alias", "answer_id": "b"}
        missing = {"stage": "not_found", "candidate_ids": []}
        suggestion = {"stage": "confirm", "candidate_ids": ["a"]}
        self.assertEqual(bench.change_type(missing, accepted), "newly_accepted")
        self.assertEqual(bench.change_type(accepted, other), "changed_identity")
        self.assertEqual(bench.change_type(suggestion, missing), "changed_suggestions")
        self.assertEqual(bench.change_type(accepted, {"stage":"alias","answer_id":"a"}), "changed_stage_or_basis")

    def test_published_culture_archive_scores_survive_catalog_changes(self):
        past = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)
        now = past + timedelta(days=5)
        catalog = self.catalog
        qs = culture_questions(catalog)
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "game.sqlite3"
            rounds = []
            # Publish all 40 culture questions in four synthetic test dives.
            ids = list(qs)
            for n in range(0, len(ids), 10):
                day = past + timedelta(days=n//10)
                challenge = daily.publish(db, catalog, question_ids=ids[n:n+10], now=day)
                daily.start(db, catalog, "synthetic-archive-auditor", now=day)
                q = qs[ids[n]]
                raw = q["answers"][0]["name"]
                result = daily.answer(db, challenge["challenge_id"], "synthetic-archive-auditor", 1, raw, now=day)
                self.assertEqual(result["submission_status"], "accepted")
                replay = archive.start(db, catalog, challenge["date"], now=now)
                check = archive.check(db, challenge["date"], replay["challenge_id"], 1, raw, now=now)
                self.assertEqual(check["game_points"], result["scorecard"]["game_score"])
                rounds.append((challenge, raw, check))
            before = archive_audit.audit(db)
            self.assertEqual(before["published_challenges"], 4)
            self.assertEqual(sum(d["canonical_rewards"] for d in before["days"]), 2045)
            self.assertEqual(sum(d["picks_checked"] for d in before["days"]), 4)
            self.assertFalse(before["receipt_errors"])
            self.assertEqual(before, json.loads((bench.FIXTURES / "archive-synthetic.json").read_text(encoding="utf-8")))
            # A destructive simulated future membership/alias edit to the
            # live catalog cannot change previously published archives.
            changed = deepcopy(catalog)
            for q in culture_questions(changed).values():
                q["version"] += 1
                q["answers"].pop(0)
            for challenge, raw, check in rounds:
                replay = archive.start(db, changed, challenge["date"], now=now)
                self.assertEqual(replay["challenge_id"], challenge["challenge_id"])
                self.assertEqual(archive.check(db, challenge["date"], replay["challenge_id"],
                                               1, raw, now=now), check)
            self.assertEqual(archive_audit.audit(db), before)
            # Corrupt one stored receipt (synthetic DB only). Audit must fail.
            with closing(sqlite3.connect(db)) as con, con:
                day, key, pos, encoded = con.execute("SELECT day,participant_key,position,receipt FROM daily_picks LIMIT 1").fetchone()
                receipt = json.loads(encoded)
                receipt["rarity"]["points"] = 99999
                con.execute("UPDATE daily_picks SET receipt=? WHERE day=? AND participant_key=? AND position=?",
                            (json.dumps(receipt), day, key, pos))
            self.assertTrue(archive_audit.audit(db)["receipt_errors"])
