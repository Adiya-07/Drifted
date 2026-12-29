import json
from pathlib import Path
import shutil
import tempfile
import unittest

from engine.catalog import normalize
from engine.match import AnswerMatcher
from tools import culture_sources as source
from tools import global_culture_preview as preview


class CultureSourcesTests(unittest.TestCase):
    def test_projected_sources_and_tamper(self):
        rows = source.read_pack()
        self.assertEqual({r["source"] for r in rows}, set(source.SOURCES))
        self.assertGreater(len(rows), 1500)
        self.assertTrue(all(source.source_metadata(source.reference(r)) for r in rows))
        self.assertTrue(any(r["name"] == "Bengali" and "Bengali script" in r["aliases"] for r in rows))
        self.assertFalse(any(r["record_id"] in source.SCRIPT_CODES_EXCLUDED for r in rows if r["source"] == "unicode"))
        self.assertFalse(any(r["record_id"] in source.NON_GENEALOGICAL for r in rows if r["question"] == "language-families"))
        self.assertFalse(any(r["source"] == "nga" and r["question"] not in {"paintings", "sculptures"} for r in rows))
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "pack"
            shutil.copytree(source.PACK, p)
            with (p / "unicode.jsonl").open("ab") as f:
                f.write(b"\n")
            with self.assertRaisesRegex(ValueError, "digest"):
                source.read_pack(p)
            shutil.copyfile(source.PACK / "unicode.jsonl", p / "unicode.jsonl")
            (p / "unicode-license.txt").write_text("changed", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "digest"):
                source.read_pack(p)

    def test_adapters_filter_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "source.txt"
            p.write_text("sc ; Beng ; Bengali\nsc ; Zyyy ; Common\nsc ; Latn ; Latin\nblk ; Greek ; Greek\n", encoding="utf-8")
            rows = source.unicode_rows(p)
            self.assertEqual({r["name"] for r in rows}, {"Bengali", "Latin"})
            self.assertFalse(any(r["record_id"] in r["aliases"] for r in rows))
            p.write_text("ID,Name,Level,Family_ID,ISO639P3code\n"
                         "indo1319,Indo-European,family,,\n"
                         "sign1238,Sign Language,family,,\n"
                         "xxxx1234,A Sign Language,language,sign1238,ase\n"
                         "yyyy1234,A Dialect,dialect,indo1319,eng\n"
                         "zzzz1234,A Language,language,indo1319,eng\n", encoding="utf-8")
            self.assertEqual({r["question"] for r in source.glottolog_rows(p)},
                             {"language-families","sign-languages","languages"})
            p.write_text('objectid,title,classification,accessioned\n1,"A, B",Painting,1\n'
                         '2,An object,Print,1\n3,Untitled,Sculpture,1\n4,"Partial', encoding="utf-8")
            self.assertEqual([r["record_id"] for r in source.nga_rows(p, allow_truncated_tail=True)], ["1"])
            with self.assertRaises(Exception):
                source.nga_rows(p)

    def test_alias_collision_does_not_change_existing_identity(self):
        draft = {"id":"global-culture-scripts","answers":[{"id":"old","name":"Latin","aliases":[{"text":"Roman","basis":"reviewed"}],"source_ids":["https://www.wikidata.org/wiki/Q1"]}]}
        rows = [source.record("unicode","Beng","scripts","Bengali",["Bengali script","Roman"]),
                source.record("unicode","Latn","scripts","Roman"),
                source.record("unicode","Grek","scripts","Greek",["Bengali script"])]
        report = source.merge([draft], rows)
        matcher = AnswerMatcher({"questions":[draft]})
        self.assertEqual(matcher.validate(draft["id"], "Roman")["answer"]["id"],"old")
        self.assertNotEqual(matcher.validate(draft["id"], "Bengali script")["status"],"accepted")
        self.assertEqual(len(report["quarantine"]),4)

    def test_real_merge_and_prior_cases(self):
        drafts,_ = preview.read_pack()
        original = {q["id"]:{a["id"]:normalize(a["name"]) for a in q["answers"]} for q in drafts}
        baseline=preview.diagnostics(drafts)
        report=source.merge(drafts,source.read_pack())
        self.assertEqual(len(report["per_question"]),6)
        self.assertGreater(sum(v.get("new_names",0) for v in report["per_question"].values()), 1000)
        self.assertTrue(report["quarantine"])
        for q in drafts:
            current={a["id"]:normalize(a["name"]) for a in q["answers"]}
            self.assertEqual({key:current[key] for key in original[q["id"]]},original[q["id"]])
        after=preview.diagnostics(drafts)
        for group in ("editorial","fresh","holdout"):
            self.assertGreaterEqual(after[group]["accepted"],baseline[group]["accepted"])
        matcher=AnswerMatcher({"questions":drafts})
        self.assertEqual(matcher.validate("global-culture-scripts","Bengali script")["status"],"accepted")
        for key, values in {
            "scripts":["Zyyy","Zinh","Unknown","Common"],
            "language-families":["Persian","Unclassified","Bookkeeping","Sign Language"],
            "paintings":["Mona Lisa remix","a paintbrush"],
            "sculptures":["oil painting","a sculpture"],
        }.items():
            for value in values:
                self.assertNotEqual(matcher.validate("global-culture-"+key,value)["status"],"accepted",(key,value))


if __name__ == "__main__":
    unittest.main()
