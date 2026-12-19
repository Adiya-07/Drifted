"""Offline tests with deliberately synthetic SPARQL result rows."""
import csv
import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from engine.catalog import build_catalog
from engine.wikidata import cast_query, credit_query, candidate_report, discover

DATA=Path(__file__).resolve().parents[1]/"data"


def row(qid, title=None, year=None, lang=None):
    fields={"film":{"type":"uri","value":f"http://www.wikidata.org/entity/{qid}"}}
    for key,value in [("filmLabel",title),("release",f"{year}-01-01T00:00:00Z" if year else None),("languageLabel",lang)]:
        if value is not None: fields[key]={"type":"literal","value":value}
    return fields


def payload(*rows):
    return {"results":{"bindings":list(rows)}}


class CandidateDiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        catalog=build_catalog(DATA)
        cls.question=next(q for q in catalog["questions"] if q["id"]=="cinema-dulquer-salmaan")

    def test_safe_person_id_query(self):
        self.assertIn("wd:Q1105021",cast_query("Q1105021"))
        self.assertIn("wdt:P161",cast_query("Q1105021"))
        for invalid in ("Q0","Q1105021} DROP ALL","123"):
            with self.assertRaises(ValueError):
                cast_query(invalid)

    def test_group_by_entity_not_title(self):
        report=candidate_report(payload(row("Q900000001","Charlie",2015,"Malayalam"),
                                        row("Q900000001","Charlie",2016,"Tamil"),
                                        row("Q900000002","Charlie",2020,"Malayalam")),self.question)
        self.assertEqual(report["candidate_count"],2)
        a=report["candidates"][0]
        self.assertEqual(a["release_years"],[2015,2016])
        self.assertEqual(a["languages"],["Malayalam","Tamil"])
        self.assertEqual(a["review_status"],"needs_review")
        self.assertIn("film-malayalam-2015-charlie",a["possible_existing_film_ids"])

    def test_missing_metadata_is_reviewable(self):
        report=candidate_report(payload(row("Q900000003")),self.question)
        a=report["candidates"][0]
        self.assertEqual((a["titles"],a["release_years"],a["languages"]),([],[],[]))
        self.assertEqual(a["review_status"],"needs_review")

    def test_out_of_scope_candidates_flagged(self):
        report=candidate_report(payload(row("Q900000004","Unrelated",2012,"Telugu"),
                                        row("Q900000005","Older",1990,"Malayalam")),self.question)
        self.assertTrue(all(a["review_status"]=="possibly_out_of_scope" for a in report["candidates"]))

    def test_malformed_result_rejected(self):
        for raw in ({},[],{"results":[]},payload({"film":{"value":"https://example.com/not-wikidata"}})):
            with self.assertRaises(ValueError):
                candidate_report(raw,self.question)

    def test_mock_http_transport(self):
        class Response(io.BytesIO):
            status=200
        body=payload(row("Q900000001","Charlie",2015,"Malayalam"))
        with patch("engine.wikidata.urlopen",return_value=Response(json.dumps(body).encode())) as client:
            self.assertEqual(discover("Q1105021",timeout=5),body)
            request=client.call_args.args[0]
            self.assertTrue(request.full_url.startswith("https://query.wikidata.org/sparql?"))
            self.assertIn("application/sparql-results+json",request.get_header("Accept"))
            self.assertEqual(client.call_args.kwargs["timeout"],5)


    def test_live_snapshots_and_unmatched_review_coverage(self):
        totals = {"rajinikanth":160, "dulquer-salmaan":40, "puneeth-rajkumar":36, "allu-arjun":24}
        with (DATA/"candidate_reviews.csv").open(encoding="utf-8",newline="") as f:
            reviews = {(r["person_id"],r["wikidata_id"]):r for r in csv.DictReader(f)}
        unmatched = set()
        for person, count in totals.items():
            report = json.loads((DATA/"candidates"/f"{person}-candidates.json").read_text(encoding="utf-8"))
            self.assertEqual(report["candidate_count"],count)
            self.assertEqual(len(report["candidates"]),count)
            for item in report["candidates"]:
                if item["review_status"] == "needs_review" and not item["possible_existing_film_ids"]:
                    unmatched.add((person,item["wikidata_id"]))
        self.assertEqual(set(reviews),unmatched)
        self.assertTrue(all(r["evidence_url"].startswith("https://") for r in reviews.values()))

    def test_reviewed_aliases_are_accepted_without_playtest(self):
        from engine.match import AnswerMatcher
        matcher = AnswerMatcher(build_catalog(DATA))
        with (DATA/"candidate_reviews.csv").open(encoding="utf-8",newline="") as f:
            for row in csv.DictReader(f):
                if row["decision"] == "reviewed_alias":
                    result=matcher.validate("cinema-"+row["person_id"],row["candidate_title"])
                    self.assertEqual(result["status"],"accepted",row)
                    self.assertEqual(result["answer"]["film_id"],row["film_id"])
                elif row["decision"] in {"unverified_credit","narration_exclusion","format_exclusion","unverified_release","language_exclusion","date_exclusion"}:
                    result=matcher.validate("cinema-"+row["person_id"],row["candidate_title"])
                    self.assertNotEqual(result["status"],"accepted",row)

    def test_director_and_composer_properties(self):
        self.assertIn("wdt:P57 wd:Q174648", credit_query("Q174648", ["director"]))
        q = credit_query("Q4765271", ["composer", "score_composer", "song_composer"])
        self.assertIn("wdt:P86 wd:Q4765271", q)
        self.assertNotIn("wdt:P161", q)
        q = credit_query("Q174648", ["director", "acting"])
        self.assertIn("(wdt:P161|wdt:P57)", q)

    def test_unsupported_roles_rejected(self):
        for bad in ([], ["playback_singer"], ["director) DROP ALL"], "director", [None]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                credit_query("Q174648", bad)

    def test_composer_transport_uses_correct_predicate(self):
        from urllib.parse import urlparse, parse_qs
        class Response(io.BytesIO):
            status = 200
        with patch("engine.wikidata.urlopen", return_value=Response(json.dumps(payload()).encode())) as client:
            discover("Q4765271", credit_kinds=["composer", "song_composer"])
            query = parse_qs(urlparse(client.call_args.args[0].full_url).query)["query"][0]
            self.assertIn("wdt:P86 wd:Q4765271", query)

    def test_creator_candidates_do_not_modify_catalog(self):
        q = next(q for q in build_catalog(DATA)["questions"] if q["id"] == "cinema-mani-ratnam")
        report = candidate_report(payload(row("Q900000001", "Unverified film", 2000, "Tamil")), q)
        self.assertEqual(report["credit_kinds"], ["director"])
        self.assertEqual(report["candidates"][0]["review_status"], "needs_review")
        self.assertEqual(len(q["answers"]), 29)
        self.assertNotIn("Unverified film", {a["name"] for a in q["answers"]})
