"""Offline tests for scoped animal data and conservative existing-bank imports."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from engine.catalog import build_catalog, question_fingerprint
from engine.match import AnswerMatcher
from tools import bulk_import as bulk, bulk_animals as animals


SOURCE = bulk.Source("test", "https://example.com/fixture.csv", "fixture", "CC0", "fixture", "0"*64)


def mammal(ident, common, scientific, aliases="", extinct="0", domestic="0", flagged="0"):
    return dict(id=str(ident), sciName=scientific.replace(" ", "_"), mainCommonName=common,
                otherCommonNames=aliases, genus=scientific.split()[0], order="fixture", family="fixture",
                extinct=extinct, domestic=domestic, flagged=flagged)


def synset(members, parents, definition="animal type"):
    return {"members": members, "hypernym": parents, "partOfSpeech": "n", "definition": [definition]}


class AnimalBulkTests(TestCase):
    def test_mdd_scope_and_alias_ownership(self):
        source_rows = [
            mammal(1, "River Cat", "Felis rivera", "Variant Cat|Shared label"),
            mammal(2, "Forest Cat", "Felis foresta", "Shared label|Domestic label"),
            mammal(3, "Domestic label", "Felis domestica", domestic="1"),
            mammal(4, "Extinct Cat", "Felis extincta", extinct="1"),
            mammal(5, "Flagged Cat", "Felis flaggata", flagged="1"),
            mammal(6, "Human", "Homo sapiens"),
        ]
        rows, counts = animals.mdd_records(SOURCE, source_rows)
        self.assertEqual([r.label for r in rows], ["River Cat", "Forest Cat"])
        self.assertEqual(rows[0].aliases, ("Felis rivera", "Variant Cat"))
        self.assertEqual(rows[1].aliases, ("Felis foresta",))
        self.assertEqual(counts["held_shared_alias"], 3)
        for reason in ("domestic", "extinct", "flagged", "human"):
            self.assertEqual(counts["held_" + reason], 1)
        with self.assertRaisesRegex(ValueError, "duplicate MDD"):
            animals.mdd_records(SOURCE, source_rows + source_rows)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "not-release.csv"
            path.write_text("bad data", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                animals.mdd(path)

    def test_wordnet_evidence_path_and_excluded_subtree(self):
        root, child, grandchild, excluded, wrong, unrelated, fossil = [f"{i:08}-n" for i in range(1, 8)]
        records = {
            root: synset(["insect"], ["99999999-n"]),
            child: synset(["beetle", "shared"], [root]),
            grandchild: synset(["ladybug"], [child]),
            excluded: synset(["springtail"], [root]),
            wrong: synset(["bristly springtail"], [excluded, child]),
            unrelated: synset(["spider", "shared"], ["99999999-n"]),
            fossil: synset(["ancient insect"], [child], "extinct fossil"),
        }
        spec = {"q": (root, "insect", {excluded})}
        rows, counts = animals.taxonomy_records(SOURCE, records, spec)
        self.assertEqual([r.label for r in rows["q"]], ["beetle", "ladybug"])
        self.assertEqual(rows["q"][0].aliases, ())
        self.assertEqual(rows["q"][1].facts["hypernym_path"], [grandchild, child, root])
        self.assertEqual(counts["by_question"]["q"]["held_excluded_subtree"], 2)
        self.assertEqual(counts["by_question"]["q"]["held_shared_alias"], 1)
        with self.assertRaisesRegex(ValueError, "root or exclusion"):
            animals.taxonomy_records(SOURCE, records, {"q": (root, "reptile", set())})

    def test_existing_reserved_spellings_and_explicit_link(self):
        q = bulk.Question("existing", "Name an animal", "nature", "fixture")
        old = {"id": q.id, "answers": [
            {"id": "old-a", "name": "Platypus", "aliases": [{"text": "Duck-billed Platypus", "basis": "reviewed"}]},
            {"id": "old-b", "name": "Bear", "aliases": [{"text": "Brown beast", "basis": "curated_pending_native_speaker_review"}]},
        ]}
        candidates = [
            bulk.Candidate("test", "1", "Platypus", ("Duck-billed Platypus", "Ornithorhynchus anatinus")),
            bulk.Candidate("test", "2", "Civet", ("Brown beast", "Civet cat")),
            bulk.Candidate("test", "3", "Bear", ("Ursus",)),
        ]
        draft, ledger, counts = bulk.compile_question(q, candidates, {"test": SOURCE})
        result, evidence, stats = bulk.reserve_existing(draft, ledger, counts, old,
            {("test", "1"): (q.id, "old-a", "Platypus")})
        self.assertEqual(stats["canonical_answers"], 1)
        self.assertEqual(stats["linked_existing_identities"], 1)
        self.assertEqual(stats["held_existing_name"], 1)
        self.assertEqual(stats["preview_total_canonical_answers"], 3)
        a = next(a for a in result["answers"] if a["id"] == "old-a")
        self.assertEqual([v["text"] for v in a["aliases"]], ["Ornithorhynchus anatinus"])
        c = next(a for a in result["answers"] if a["name"] == "Civet")
        self.assertEqual([v["text"] for v in c["aliases"]], ["Civet cat"])
        self.assertEqual(next(r for r in evidence if r["record"] == "1")["answer_id"], "old-a")

    def test_review_extension_preserves_existing_identity_and_blocks_daily(self):
        live = build_catalog(bulk.DATA)
        qid = "p4-wild-mammals"
        old = next(q for q in live["questions"] if q["id"] == qid)
        record = next(a for a in old["answers"] if a["name"] == "Platypus")
        mdd_source = bulk.Source("mdd-v2-5", animals.MDD_URL, "fixture", "CC-BY-4.0", "fixture", "0"*64)
        rows = [
            bulk.Candidate(mdd_source.key, "1000001", "Platypus", ("Ornithorhynchus anatinus",)),
            bulk.Candidate(mdd_source.key, "3", "Fixture Marmot", ("Fixture Marmot Alias",)),
        ]
        with TemporaryDirectory() as tmp, mock.patch.object(animals, "mdd", return_value=(mdd_source, {qid: rows}, {})):
            out = Path(tmp)/"review"
            report = bulk.run(out, mdd_path="fixture.csv")
            self.assertEqual(report["questions"][qid]["canonical_answers"], 1)
            self.assertEqual(report["questions"][qid]["accepted_aliases"], 2)
            after = build_catalog(out/"data")
            repaired = next(q for q in after["questions"] if q["id"] == qid)
            self.assertTrue(repaired["review_only"])
            self.assertEqual(repaired["version"], old["version"] + 1)
            self.assertEqual(len(repaired["answers"]), len(old["answers"]) + 1)
            matcher = AnswerMatcher(after)
            self.assertEqual(matcher.validate(qid, "Ornithorhynchus anatinus")["answer"]["id"], record["id"])
            self.assertEqual(matcher.validate(qid, "Fixture Marmot Alias")["answer"]["name"], "Fixture Marmot")
            before_fps = {q["id"]: question_fingerprint(live, q) for q in live["questions"] if q["id"] != qid}
            self.assertEqual(before_fps, {q["id"]: question_fingerprint(after,q) for q in after["questions"] if q["id"] != qid})
            from engine import daily
            from datetime import datetime, timezone
            with self.assertRaisesRegex(ValueError, "Review-only"):
                daily.publish(out/"build/test.sqlite3", after, daily.COMMON_DAILY_START, [qid],
                              now=datetime(2026,12,30,12,tzinfo=timezone.utc))
