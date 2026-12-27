"""Regression gates for the curated multilingual batch, not an accuracy survey."""
import csv
import json
import tempfile
import unittest
from pathlib import Path

from engine.catalog import audit, build_catalog
from engine.estimates import for_question
from engine.match import AnswerMatcher
from tools.audit_wikidata_candidates import audit_file

ROOT = Path(__file__).resolve().parents[1]


class WikidataImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(ROOT / 'data')
        cls.matcher = AnswerMatcher(cls.catalog)
        cls.questions = {q['id']: q for q in cls.catalog['questions']}
        with (ROOT/'data/candidates/phase73-wikidata-reviewed.csv').open(encoding='utf-8', newline='') as f:
            cls.reviews = list(csv.DictReader(f))

    def test_every_promoted_label_has_one_exact_match_and_source(self):
        for row in self.reviews:
            qid, aid, label = (row[k] for k in ('question_id','answer_id','label'))
            with self.subTest(question=qid, label=label):
                result = self.matcher.validate(qid, label)
                self.assertEqual(result['status'], 'accepted')
                self.assertEqual(result['answer']['id'], aid)
                self.assertIn(row['source_id'], self.questions[qid]['source_ids'])
                self.assertEqual(row['evidence_url'], 'https://www.wikidata.org/wiki/' + row['source_record'])
                tiers = for_question(self.questions[qid])
                self.assertIn(aid, tiers)
                if row['kind'] == 'answer':
                    self.assertEqual(tiers[aid], row['estimate_tier'])
                else:
                    self.assertEqual(result['answer']['match_basis'], 'reviewed')

    def test_local_language_aliases_share_canonical_score(self):
        cases = [
            ('casual-fruits','Mango',['மாம்பழம்','മാമ്പഴം','మామిడిపండు','ಮಾವಿನ ಹಣ್ಣು','maambazham','mamidipandu']),
            ('casual-vegetables','Okra',['வெண்டைக்காய்','വെണ്ടയ്ക്ക','బెండకాయ','ಬೆಂಡೆಕಾಯಿ','vendakkai','bendakaya']),
            ('casual-spices-herbs','Cardamom',['ஏலக்காய்','ഏലക്ക','ఏలకులు','ಏಲಕ್ಕಿ','elakkai','elakki']),
            ('p4-furniture','Chair',['நாற்காலி','കസേര','కుర్చీ','ಕುರ್ಚಿ','narkali','kasera']),
            ('food-south-breakfast','Dosa',['தோசை','ദോശ','దోసె','ದೋಸೆ','thosai','dosai']),
            ('p4-wild-mammals','Lion',['சிங்கம்','സിംഹം','సింహం','ಸಿಂಹ','singam','simham']),
        ]
        for qid, canonical, names in cases:
            answer = self.matcher.validate(qid, canonical)['answer']
            for name in names:
                with self.subTest(question=qid, alias=name):
                    result = self.matcher.validate(qid,name)
                    self.assertEqual(result['status'],'accepted')
                    self.assertEqual(result['answer']['id'],answer['id'])

    def test_known_bad_candidate_classes_and_cross_prompt_leakage(self):
        cases = [
            ('casual-fruits','Banana chip'), ('casual-fruits','Apple of Discord'),
            ('casual-vegetables','Kimchi'), ('casual-vegetables','Pickle pizza'),
            ('casual-spices-herbs','Table salt'), ('p4-furniture','Sundial'),
            ('p4-furniture','Coffin'), ('p4-furniture','Stations of the Cross'),
            ('p4-birds','Crocodile'), ('p4-wild-mammals','Domestic llama'),
            ('p4-fish','Narwhal'), ('p4-fish','Q549760'),
            ('p42-south-idli','Sambar'), ('p4-dosa-types','Sambar'),
            ('p41-south-curries','Gulab jamun'),
            ('casual-indian-sweets','Limequat'), ('p4-breads','Nasi lemak'),
        ]
        for qid, label in cases:
            with self.subTest(question=qid,label=label):
                self.assertNotEqual(self.matcher.validate(qid,label)['status'],'accepted')

    def test_audit_report_matches_review_totals(self):
        report = json.loads((ROOT/'docs/phase-7.3-wikidata-audit.json').read_text(encoding='utf-8'))
        selected = report['categories']
        self.assertEqual(sum(r['approved_answer_rows'] for r in selected.values()),
                         sum(r['kind']=='answer' for r in self.reviews))
        self.assertEqual(sum(r['approved_alias_rows'] for r in selected.values()),
                         sum(r['kind']=='alias' for r in self.reviews))
        self.assertLess(sum(r['records_used_for_editorial_decisions'] for r in selected.values()),
                        report['category_records_total'])
        for q in self.questions.values():
            self.assertEqual(len(for_question(q)),len(q['answers']))

    def test_candidate_audit_rejects_duplicate_ids(self):
        example = {'id':'wd:Q123', 'category':'fish', 'canonical':'Example',
                   'source':'Wikidata (CC0)', 'verified':False,
                   'native':{}, 'aliases_en':[], 'romanised_unverified':{}}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'fish.jsonl'
            path.write_text(json.dumps(example)+'\n'+json.dumps(example)+'\n',encoding='utf-8')
            with self.assertRaises(ValueError):
                audit_file(path,'fish')

if __name__ == '__main__':
    unittest.main()
