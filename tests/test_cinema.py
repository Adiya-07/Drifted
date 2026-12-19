import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from engine.catalog import build_catalog, normalize
from engine.match import AnswerMatcher

DATA = Path(__file__).resolve().parents[1] / "data"


def append_row(path, row):
    with path.open("a", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow(row)


class FilmographyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(DATA)
        cls.strict = AnswerMatcher(cls.catalog)
        cls.playtest = AnswerMatcher(cls.catalog, allow_unreviewed_aliases=True)

    def test_four_credit_scopes(self):
        questions = {q["id"]: q for q in self.catalog["questions"]}
        for qid in ("cinema-rajinikanth","cinema-dulquer-salmaan","cinema-puneeth-rajkumar","cinema-allu-arjun"):
            spec = questions[qid]["filmography"]
            for answer in questions[qid]["answers"]:
                self.assertTrue(spec["start_year"] <= answer["release_year"] <= spec["end_year"])
                if spec["languages"]:
                    self.assertTrue(set(answer["languages"]) & set(spec["languages"]))
                self.assertTrue(set(answer["credit_kinds"]) <= set(spec["credit_kinds"]))

    def test_deep_cuts_and_cameos(self):
        for qid,title in [
            ("cinema-rajinikanth","Bhagya Debata"),
            ("cinema-rajinikanth","Ra.One"),
            ("cinema-rajinikanth","Lal Salaam"),
            ("cinema-rajinikanth","Kathanayakudu"),
            ("cinema-dulquer-salmaan","Annmariya Kalippilaanu"),
            ("cinema-dulquer-salmaan","Lokah Chapter 1: Chandra"),
            ("cinema-puneeth-rajkumar","Padde Huli"),
            ("cinema-allu-arjun","Shankar Dada Zindabad"),
            ("cinema-allu-arjun","Yevadu"),
        ]:
            with self.subTest(qid=qid,title=title):
                self.assertEqual(self.strict.validate(qid,title)["status"],"accepted")

    def test_language_filter_and_bilingual_original(self):
        for title in ("Lucky Baskhar","Mahanati","Kaantha","Vaayai Moodi Pesavum"):
            self.assertNotEqual(self.strict.validate("cinema-dulquer-salmaan",title)["status"],"accepted")
        for title in ("Samsaaram Arogyathinu Haanikaram","Solo"):
            self.assertEqual(self.strict.validate("cinema-dulquer-salmaan",title)["status"],"accepted")

    def test_excluded_credits_and_formats(self):
        for qid,title in [
            ("cinema-rajinikanth","Cinema Veeran"),
            ("cinema-rajinikanth","Mappillai"),
            ("cinema-puneeth-rajkumar","Gandhada Gudi"),
            ("cinema-puneeth-rajkumar","Kavaludaari"),
            ("cinema-puneeth-rajkumar","Bahaddur"),
            ("cinema-puneeth-rajkumar","Bettada Hoovu"),
            ("cinema-puneeth-rajkumar","Hostel Hudugaru Bekkagiddare"),
            ("cinema-allu-arjun","I Am That Change"),
            ("cinema-allu-arjun","Swathi Muthyam"),
            ("cinema-dulquer-salmaan","Guns & Gulaabs"),
            ("cinema-dulquer-salmaan","Koothara"),
        ]:
            with self.subTest(qid=qid,title=title):
                self.assertNotEqual(self.playtest.validate(qid,title)["status"],"accepted")

    def test_film_id_and_year_alias(self):
        qid = "cinema-rajinikanth"
        a=self.strict.validate(qid,"Baashha")
        b=self.strict.validate(qid,"Baashha (1995)")
        self.assertEqual(a["answer"]["film_id"],b["answer"]["film_id"])
        self.assertEqual(a["answer"]["release_year"],1995)
        self.assertEqual(b["answer"]["match_basis"],"reviewed")

    def test_numeric_title_does_not_collapse(self):
        qid="cinema-rajinikanth"
        self.assertNotEqual(normalize("2.0"),normalize("20"))
        self.assertEqual(self.strict.validate(qid,"2.0")["status"],"accepted")
        self.assertNotEqual(self.playtest.validate(qid,"20")["status"],"accepted")

    def test_regional_aliases_and_abbreviations(self):
        for qid,raw,title in [
            ("cinema-rajinikanth","பாட்ஷா","Baashha"),
            ("cinema-rajinikanth","Robot","Enthiran"),
            ("cinema-dulquer-salmaan","NPCB","Neelakasham Pachakadal Chuvanna Bhoomi"),
            ("cinema-dulquer-salmaan","ചാർലി","Charlie"),
            ("cinema-puneeth-rajkumar","ರಾಜಕುಮಾರ","Raajakumara"),
            ("cinema-allu-arjun","DJ","DJ: Duvvada Jagannadham"),
            ("cinema-allu-arjun","దేశముదురు","Desamuduru"),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(self.playtest.validate(qid,raw)["answer"]["name"],title)

    def test_typo_stays_suggestion(self):
        result=self.playtest.validate("cinema-rajinikanth","Chandramukhii")
        self.assertEqual(result["status"],"confirm")
        self.assertEqual(result["candidates"][0]["name"],"Chandramukhi")

    def test_duplicate_title_disambiguates(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/"data"; shutil.copytree(DATA,data)
            append_row(data/"films.csv",["film-tamil-2001-baba","Baba",2001,"Tamil","feature"])
            append_row(data/"film_credits.csv",["film-tamil-2001-baba","rajinikanth","acting","rajini-filmography"])
            p=data/"manifest.json"; m=json.loads(p.read_text(encoding="utf-8"))
            for q in m["questions"]:
                if q["id"]=="cinema-rajinikanth": q["expected_answers"]+=1
            p.write_text(json.dumps(m,ensure_ascii=False),encoding="utf-8")
            matcher=AnswerMatcher(build_catalog(data))
            result=matcher.validate("cinema-rajinikanth","Baba")
            self.assertEqual(result["status"],"ambiguous")
            self.assertEqual({a["release_year"] for a in result["candidates"]},{2001,2002})
            self.assertEqual(matcher.validate("cinema-rajinikanth","Baba (2002)")["answer"]["release_year"],2002)

    def test_multiple_credits_do_not_duplicate_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/"data"; shutil.copytree(DATA,data)
            append_row(data/"film_credits.csv",["film-tamil-2025-coolie","rajinikanth","cameo","rajini-filmography"])
            catalog=build_catalog(data)
            q=next(q for q in catalog["questions"] if q["id"]=="cinema-rajinikanth")
            records=[a for a in q["answers"] if a["film_id"]=="film-tamil-2025-coolie"]
            self.assertEqual(len(records),1)
            self.assertEqual(records[0]["credit_kinds"],["acting","cameo"])

    def test_duplicate_credit_blocks_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/"data"; shutil.copytree(DATA,data)
            with (data/"film_credits.csv").open(encoding="utf-8",newline="") as f:
                reader=csv.reader(f);next(reader); row=next(reader)
            append_row(data/"film_credits.csv",row)
            with self.assertRaisesRegex(ValueError,"Duplicate film credit"):
                build_catalog(data)

    def test_unknown_film_credit_reference_blocks_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/"data"; shutil.copytree(DATA,data)
            append_row(data/"film_credits.csv",["film-missing","rajinikanth","acting","rajini-filmography"])
            with self.assertRaisesRegex(ValueError,"Invalid film credit"):
                build_catalog(data)

    def test_unknown_credit_provenance_blocks_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/"data"; shutil.copytree(DATA,data)
            append_row(data/"film_credits.csv",["film-tamil-2025-coolie","rajinikanth","cameo","unknown-source"])
            with self.assertRaisesRegex(ValueError,"Unregistered film credit source"):
                build_catalog(data)

    def test_expected_count_blocks_missing_film(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/"data"; shutil.copytree(DATA,data)
            path=data/"film_credits.csv"
            lines=path.read_text(encoding="utf-8").splitlines()
            path.write_text("\n".join(line for line in lines if not line.startswith("film-tamil-2025-coolie,"))+"\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"expected"):
                build_catalog(data)

    def test_question_scoped_identity_for_shared_film(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/"data"; shutil.copytree(DATA,data)
            # Synthetic second question about the same actor and film set.
            p=data/"manifest.json"; m=json.loads(p.read_text(encoding="utf-8"))
            q=next(q for q in m["questions"] if q["id"]=="cinema-rajinikanth")
            m["questions"].append({**q,"id":"cinema-synthetic-other"})
            p.write_text(json.dumps(m,ensure_ascii=False),encoding="utf-8")
            matcher=AnswerMatcher(build_catalog(data))
            a=matcher.validate("cinema-rajinikanth","Petta")["answer"]
            b=matcher.validate("cinema-synthetic-other","Petta")["answer"]
            self.assertEqual(a["film_id"],b["film_id"])
            self.assertNotEqual(a["id"],b["id"])
