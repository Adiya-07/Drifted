import csv
from hashlib import sha256
from unittest import TestCase

from engine import everyday
from engine.catalog import normalize
from engine.explore_match import ExploreMatcher
from tools.answer_reliability import DEFAULT, read_cases
from tools.phase18_audit import audit_menu


class Phase18Tests(TestCase):
    def match(self, topic, text):
        key = "everyday-" + topic
        q = everyday.compile_question(key, everyday.banks()[key], "2027-01-02")
        result = ExploreMatcher(q).validate(key, text)
        return result.get("answer", {}).get("name")

    def test_specific_answers_win_and_subtypes_stay_local(self):
        self.assertEqual(self.match("bookmark", "train ticket"), "Train ticket")
        self.assertEqual(self.match("pocket", "train ticket"), "Ticket")
        self.assertEqual(self.match("lost", "my spare hotel keys"), "Key")
        self.assertIsNone(self.match("magic", "my spare hotel keys"))
        self.assertIsNone(self.match("paper", "a movie ticket website"))

    def test_quantity_agreement_and_distractors(self):
        for text in ("a few clean towels", "3 soft bath towels", "several blue towels"):
            self.assertEqual(self.match("hotel", text), "Towel")
        for text in ("three towel", "a few hotels", "ten thousand pillows",
                     "a photo of towels", "two red blue towels", "no clean pillows",
                     "a counted of towels", "three towels and soap"):
            self.assertIsNone(self.match("hotel", text), text)
        self.assertIsNone(self.match("under-bed", "a string of dirty socks"))
        self.assertIsNone(self.match("lost", "a set of keys to success"))

    def test_frozen_cases_do_not_reuse_earlier_question_guess_pairs(self):
        path = DEFAULT.with_name("phase18.tsv")
        self.assertEqual(sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
                         "4bc0a87642ff36a310285af3e87a209cccd748570253a33c512f0aaebca26d5b")
        def pairs(file):
            with file.open(encoding="utf8") as f:
                return {(r["question"], normalize(r["guess"])) for r in csv.DictReader(f, delimiter="\t")}
        probes = pairs(path)
        self.assertEqual(len(probes), 87)
        self.assertEqual(len(read_cases(path, {q for q, _ in probes})), 15)
        followup = DEFAULT.with_name("phase18_followup.tsv")
        self.assertEqual(sha256(followup.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
                         "c1554562820a5e38416a4d7685760c9b40915a4b8b14086d9b4b65ee1c1c9da0")
        extra = pairs(followup)
        self.assertEqual(len(extra), 46)
        self.assertFalse(probes & extra)
        self.assertEqual(len(read_cases(followup, {q for q, _ in extra})), 12)
        for old in DEFAULT.parent.glob("phase15*.tsv"):
            self.assertFalse((probes | extra) & pairs(old))

    def test_audit_counts_prompt_and_bank_overlap_separately(self):
        rows = [dict(id=str(i), category="food", practice_family="fruit", prompt="Name a fruit.",
                     answers=[dict(name="Mango")]) for i in range(2)]
        result = audit_menu(rows, dives=2)
        self.assertEqual(result["duplicate_prompts"], [["0", "1"]])
        self.assertEqual(result["overlapping_banks"], [["0", "1", 1.0]])
        lane = result["lanes"]["food"]
        self.assertEqual(lane["adjacent_repeats"], 2)
        self.assertEqual(lane["family_repeats"], 2)
        self.assertEqual(lane["beyond_family_floor"], 0)
