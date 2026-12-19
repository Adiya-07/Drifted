"""End-to-end correction tests; all proposed facts/evidence are synthetic."""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from engine.catalog import build_catalog
from engine.match import AnswerMatcher
from engine.reviews import submit, decide, stage, list_reports, get_report
from engine.corrections import evidence_url

DATA = Path(__file__).resolve().parents[1] / "data"
SOURCE = "https://example.test/verified-reference"
TN = "district-tn"


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.data = self.root/"data"
        shutil.copytree(DATA,self.data)
        self.db = self.root/"private.sqlite3"
        self.catalog = build_catalog(self.data)

    def submit(self,q=TN,label="Kovai",**kwargs):
        return submit(self.db,self.catalog,q,label,**kwargs)["report_id"]

    def approve(self,rid,kind="alias",**kwargs):
        return decide(self.db,self.data,rid,kind,source=SOURCE,reason="Synthetic reviewed evidence",**kwargs)

    def stage(self,rid,name="staged"):
        result = stage(self.db,self.data,rid,self.root/name)
        return result,build_catalog(self.root/name)

    def match(self,catalog,q,label,playtest=False):
        return AnswerMatcher(catalog,allow_unreviewed_aliases=playtest).validate(q,label)

    def test_report_persists_without_accepting(self):
        rid = self.submit(note="Private test note")
        report = get_report(self.db,rid,self.catalog)
        self.assertEqual(report["state"],"pending")
        self.assertEqual(report["catalog_status"],"current")
        self.assertEqual(report["question_version"],1)
        self.assertEqual(report["submissions"][0]["note"],"Private test note")
        self.assertNotEqual(self.match(self.catalog,TN,"Kovai")["status"],"accepted")
        self.assertEqual(build_catalog(self.data),self.catalog)

    def test_dedup_preserves_evidence_and_does_not_count_voters(self):
        rid = self.submit(source=SOURCE,note="First")
        result = submit(self.db,self.catalog,TN,"  KO-VAI ",source="https://example.test/second",note="Second")
        self.assertEqual(result["report_id"],rid)
        self.assertTrue(result["duplicate"])
        self.assertEqual(result["occurrences"],2)
        self.assertEqual(len(list_reports(self.db)),1)
        self.assertEqual(len(get_report(self.db,rid)["submissions"]),2)

    def test_concurrent_repeats_create_one_report(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            ids = list(pool.map(lambda _: self.submit(),range(8)))
        self.assertEqual(len(set(ids)),1)
        self.assertEqual(get_report(self.db,ids[0])["occurrences"],8)
        self.assertEqual(len(get_report(self.db,ids[0])["submissions"]),1)

    def test_different_questions_are_not_deduplicated(self):
        self.assertNotEqual(self.submit(),self.submit("district-kl","Kovai"))

    def test_accepted_invalid_unknown_inputs_rejected(self):
        for q, label in [(TN,"Coimbatore"),(TN,"!?"),(TN,""),(TN,"a"*121),("missing","Kovai"),(TN,"test\nanswer")]:
            with self.subTest(q=q,label=label),self.assertRaises(ValueError):
                self.submit(q,label)
        self.assertEqual(list_reports(self.db),[])

    def test_typo_suggestion_saved_for_review(self):
        rid=self.submit(label="Coimbatoree")
        report=get_report(self.db,rid)
        self.assertEqual(report["match_status"],"confirm")
        self.assertEqual(report["match_result"]["candidates"][0]["name"],"Coimbatore")

    def test_bad_evidence_rejected_without_network(self):
        for bad in ["http://example.test","file:///tmp/secret","https://user:pass@example.test",
                    "https://","https://example.test:bad","https://example.test/a b","https://example.test\\x"]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                evidence_url(bad)
        self.assertEqual(evidence_url(SOURCE),SOURCE)

    def test_reject_is_final_and_never_publishes(self):
        rid=self.submit(label="Mars")
        result=decide(self.db,self.data,rid,"reject",reason="Not a district")
        self.assertEqual(result["state"],"rejected")
        self.assertEqual(list_reports(self.db),[])
        self.assertEqual(len(list_reports(self.db,"rejected")),1)
        with self.assertRaisesRegex(ValueError,"final decision"):
            self.approve(rid,target="tn-coimbatore")
        with self.assertRaisesRegex(ValueError,"no approved correction"):
            self.stage(rid)
        self.assertEqual(build_catalog(self.data),self.catalog)

    def test_duplicate_after_rejection_does_not_reopen(self):
        rid=self.submit(label="Mars")
        decide(self.db,self.data,rid,"reject",reason="Not in scope")
        receipt=submit(self.db,self.catalog,TN,"MARS")
        self.assertEqual(receipt["state"],"rejected")
        self.assertEqual(receipt["occurrences"],2)
        self.assertEqual(list_reports(self.db),[])

    def test_pending_cannot_stage_and_approval_needs_evidence(self):
        rid=self.submit()
        with self.assertRaisesRegex(ValueError,"no approved correction"):
            self.stage(rid)
        with self.assertRaisesRegex(ValueError,"HTTPS"):
            decide(self.db,self.data,rid,"alias",target="tn-coimbatore",reason="Test")
        self.assertEqual(get_report(self.db,rid)["state"],"pending")

    def test_alias_promotes_provisional_and_bumps_version_only_in_stage(self):
        rid=self.submit(note="Do not copy this private note")
        self.approve(rid,target="tn-coimbatore")
        self.assertEqual(get_report(self.db,rid,self.catalog)["state"],"approved_alias")
        self.assertEqual(build_catalog(self.data),self.catalog)
        result, updated=self.stage(rid)
        self.assertEqual((result["old_version"],result["new_version"],result["answer_count"]),(1,2,38))
        self.assertEqual(result["publication"],"not_published")
        self.assertEqual(self.match(updated,TN,"Kovai")["answer"]["id"],"tn-coimbatore")
        self.assertEqual(self.match(updated,TN,"Kovai district")["status"],"accepted")
        self.assertEqual(get_report(self.db,rid,updated)["catalog_status"],"applied")
        self.assertEqual(get_report(self.db,rid,self.catalog)["catalog_status"],"current")
        self.assertNotIn("Do not copy this private note",(self.root/"staged"/"corrections.csv").read_text(encoding="utf-8"))

    def test_native_script_alias_promotion(self):
        rid=self.submit(label="கோவை")
        self.approve(rid,target="tn-coimbatore")
        _,updated=self.stage(rid)
        self.assertEqual(self.match(updated,TN,"கோவை மாவட்டம்")["answer"]["id"],"tn-coimbatore")

    def test_alias_target_must_belong_to_question(self):
        rid=self.submit()
        with self.assertRaisesRegex(ValueError,"existing answer"):
            self.approve(rid,target="kl-ernakulam")
        self.assertEqual(get_report(self.db,rid)["state"],"pending")

    def test_conflicting_provisional_alias_refused(self):
        rid=self.submit()
        with self.assertRaisesRegex(ValueError,"override"):
            self.approve(rid,target="tn-chennai")
        self.assertEqual(get_report(self.db,rid)["state"],"pending")

    def test_ambiguous_alias_cannot_be_forced_to_one_answer(self):
        rid=self.submit("district-ka","Bangalore")
        q=next(q for q in self.catalog["questions"] if q["id"]=="district-ka")
        aid=next(a["id"] for a in q["answers"] if "Bengaluru" in a["name"])
        with self.assertRaisesRegex(ValueError,"ambiguous"):
            self.approve(rid,target=aid)

    def test_missing_geography_stages_new_answer_and_source(self):
        rid=self.submit(label="Synthetic district")
        self.approve(rid,"missing",proposal={"answer_id":"tn-synthetic","canonical_name":"Synthetic district"})
        result,catalog=self.stage(rid)
        self.assertEqual(result["answer_count"],39)
        self.assertEqual(self.match(catalog,TN,"Synthetic district")["answer"]["id"],"tn-synthetic")
        self.assertEqual(len(next(q for q in self.catalog["questions"] if q["id"]==TN)["answers"]),38)
        self.assertIn("correction-"+rid,catalog["sources"])

    def test_new_film_uses_role_language_year_and_source(self):
        q="cinema-anirudh-ravichander"
        rid=self.submit(q,"Synthetic cinema")
        self.approve(rid,"missing",proposal={"film_id":"film-tamil-2020-synthetic-cinema","title":"Synthetic cinema",
                    "release_year":2020,"languages":["Tamil"],"format":"feature","credit_kind":"score_composer"})
        result,catalog=self.stage(rid)
        self.assertEqual(result["answer_count"],40)
        answer=self.match(catalog,q,"Synthetic cinema")["answer"]
        self.assertEqual(answer["film_id"],"film-tamil-2020-synthetic-cinema")
        self.assertEqual(answer["release_year"],2020)

    def test_new_film_rejects_wrong_year_language_format_and_role(self):
        base={"film_id":"film-tamil-2020-synthetic-cinema","title":"Synthetic cinema",
              "release_year":2020,"languages":["Tamil"],"format":"feature","credit_kind":"score_composer"}
        rid=self.submit("cinema-anirudh-ravichander","Synthetic cinema")
        for override in [{"release_year":2001},{"languages":["Hindi"]},{"format":"short"},{"credit_kind":"playback_singer"}]:
            with self.subTest(override=override),self.assertRaisesRegex(ValueError,"scope"):
                self.approve(rid,"missing",proposal={**base,**override})
        self.assertEqual(get_report(self.db,rid)["state"],"pending")

    def test_existing_film_credit_reuses_identity(self):
        q="cinema-mani-ratnam"
        rid=self.submit(q,"Petta")
        self.approve(rid,"missing",proposal={"film_id":"film-tamil-2019-petta","credit_kind":"director"})
        _,catalog=self.stage(rid)
        self.assertEqual(self.match(catalog,q,"Petta")["answer"]["film_id"],
                         self.match(catalog,"cinema-rajinikanth","Petta")["answer"]["film_id"])
        # Deliberately synthetic credit in temporary data, never published.
        self.assertNotEqual(self.match(self.catalog,q,"Petta")["status"],"accepted")

    def test_new_film_cannot_duplicate_existing_identity(self):
        rid=self.submit("cinema-mani-ratnam","Petta")
        with self.assertRaisesRegex(ValueError,"existing film"):
            self.approve(rid,"missing",proposal={"film_id":"film-synthetic-duplicate","title":"Petta",
                "release_year":2019,"languages":["Tamil"],"format":"feature","credit_kind":"director"})

    def test_stale_report_rejected_and_new_version_gets_new_report(self):
        rid=self.submit()
        self.approve(rid,target="tn-coimbatore")
        p=self.data/"manifest.json"
        manifest=json.loads(p.read_text(encoding="utf-8"))
        q=next(q for q in manifest["questions"] if q["id"]==TN)
        q["version"]+=1
        p.write_text(json.dumps(manifest,ensure_ascii=False),encoding="utf-8")
        current=build_catalog(self.data)
        self.assertEqual(get_report(self.db,rid,current)["catalog_status"],"stale")
        with self.assertRaisesRegex(ValueError,"stale"):
            self.stage(rid)
        new=submit(self.db,current,TN,"Kovai")
        self.assertNotEqual(new["report_id"],rid)

    def test_staging_does_not_overwrite_or_copy_private_db(self):
        rid=self.submit()
        self.approve(rid,target="tn-coimbatore")
        (self.data/"private-notes.txt").write_text("private",encoding="utf-8")
        shutil.copyfile(self.db,self.data/"local-review.sqlite3")
        self.stage(rid)
        self.assertFalse((self.root/"staged"/"local-review.sqlite3").exists())
        self.assertFalse((self.root/"staged"/"private-notes.txt").exists())
        with self.assertRaisesRegex(ValueError,"exists"):
            self.stage(rid)
        with self.assertRaisesRegex(ValueError,"outside"):
            stage(self.db,self.data,rid,self.data/"staged")

    def test_ledger_rejects_cross_question_and_unregistered_source(self):
        rid=self.submit()
        self.approve(rid,target="tn-coimbatore")
        self.stage(rid)
        path=self.root/"staged"/"corrections.csv"
        with path.open(encoding="utf-8",newline="") as f:
            rows=list(csv.reader(f))
        for col,value in [(4,"kl-ernakulam"),(6,"unknown-source")]:
            bad=[r[:] for r in rows]
            bad[1][col]=value
            with path.open("w",encoding="utf-8",newline="") as f:
                csv.writer(f).writerows(bad)
            with self.assertRaises(ValueError):
                build_catalog(path.parent)

    def test_film_alias_approval_is_question_scoped(self):
        q, other = "cinema-rajinikanth", "cinema-mani-ratnam"
        rid = self.submit(q,"தளபதி")
        self.approve(rid,target=q+"-film-tamil-1991-thalapathi")
        _,updated = self.stage(rid)
        self.assertEqual(self.match(updated,q,"தளபதி")["status"],"accepted")
        self.assertNotEqual(self.match(updated,other,"தளபதி")["status"],"accepted")
        self.assertEqual(self.match(updated,other,"தளபதி",True)["status"],"accepted")

    def test_stale_source_metadata_even_if_version_unchanged(self):
        rid = self.submit()
        path = self.data/"manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["sources"]["tn-government"]["note"] = "changed source metadata"
        path.write_text(json.dumps(manifest,ensure_ascii=False),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"stale"):
            self.approve(rid,target="tn-coimbatore")
        self.assertEqual(get_report(self.db,rid)["state"],"pending")

    def test_missing_proposal_cannot_change_another_question(self):
        path = self.data/"manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        q = next(q for q in manifest["questions"] if q["id"]=="cinema-mani-ratnam")
        manifest["questions"].append({**q,"id":"cinema-mani-ratnam-extra"})
        path.write_text(json.dumps(manifest,ensure_ascii=False),encoding="utf-8")
        self.catalog = build_catalog(self.data)
        rid = self.submit("cinema-mani-ratnam","Petta")
        with self.assertRaises(ValueError):
            self.approve(rid,"missing",proposal={"film_id":"film-tamil-2019-petta","credit_kind":"director"})
        self.assertEqual(get_report(self.db,rid)["state"],"pending")

    def test_cli_reports_and_review(self):
        base=[sys.executable,"-m","engine","--data",str(self.data),"--reviews-db",str(self.db)]
        root=DATA.parent
        receipt=json.loads(subprocess.check_output(base+["report",TN,"Kovai"],cwd=root,encoding="utf-8"))
        rid=receipt["report_id"]
        decision=json.loads(subprocess.check_output(base+["review-decide",rid,"alias","--target","tn-coimbatore",
                    "--source",SOURCE,"--reason","synthetic verification"],cwd=root,encoding="utf-8"))
        self.assertEqual(decision["state"],"approved_alias")
        result=json.loads(subprocess.check_output(base+["review-stage",rid,"--output",str(self.root/"cli-stage")],cwd=root,encoding="utf-8"))
        self.assertEqual(result["new_version"],2)
