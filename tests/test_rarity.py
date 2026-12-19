"""Phase 2.1: isolated synthetic frequency, snapshot and locale tests."""
import copy
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

from engine.catalog import build_catalog, question_fingerprint
from engine.rarity import LABELS, MIN_SAMPLE, POLICY_ID, TIER_IDS, freeze, play, record, score, snapshot_info, stats, tier_guide
from engine.reviews import fingerprint

DATA = Path(__file__).resolve().parents[1]/"data"
TN = "district-tn"

class PolicyTests(unittest.TestCase):
    def test_five_mixed_language_tiers(self):
        guide = tier_guide()
        self.assertEqual(tuple(t["tier_id"] for t in guide["tiers"]),TIER_IDS)
        self.assertEqual([t["label"] for t in guide["tiers"]],
                         ["Meh, da!","Parledu!","Adipoli, chetta!","Sakkath, guru!","Oru kodi!"])
        self.assertEqual({t["label_language"] for t in guide["tiers"]},{"ta","te","ml","kn"})

    def test_every_locale_preserves_tier_id_and_points(self):
        base = tier_guide()
        for locale in LABELS:
            guide = tier_guide(locale)
            self.assertEqual([(t["tier_id"],t["points"]) for t in guide["tiers"]],
                             [(t["tier_id"],t["points"]) for t in base["tiers"]])
            self.assertTrue(all(t["label"] for t in guide["tiers"]))
            self.assertIsNone(guide["unranked"]["points"])

    def test_invalid_locale(self):
        for bad in ("xx","",None,[]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                score(1,100,locale=bad)

    def test_cold_start_no_invented_scores(self):
        for total in (0,1,MIN_SAMPLE-1):
            result = score(0,total)
            self.assertEqual(result["tier_id"],"unranked")
            self.assertIsNone(result["points"])
        self.assertIsNone(score(0,0)["observed_share"])
        self.assertIsNone(score(0,0)["upper_share"])
        self.assertNotEqual(score(0,MIN_SAMPLE)["tier_id"],"unranked")

    def test_zero_is_not_certainty_and_jackpot_requires_evidence(self):
        small,large = score(0,100),score(0,1000)
        self.assertEqual(small["observed_share"],0)
        self.assertGreater(small["upper_share"],0.03)
        self.assertEqual(small["tier_id"],"rare")
        self.assertEqual(large["tier_id"],"kodi")
        self.assertGreater(large["upper_share"],0)
        self.assertLess(large["upper_share"],0.01)

    def test_all_tiers_from_real_formula(self):
        cases = [(300,"common",100),(150,"familiar",250),(40,"rare",500),
                 (10,"deep_cut",750),(0,"kodi",1000)]
        for count, tier, points in cases:
            result = score(count,1000)
            self.assertEqual((result["tier_id"],result["points"]),(tier,points))
            self.assertEqual(result["policy_id"],POLICY_ID)

    def test_rarity_monotone_with_count(self):
        points = [score(c,1000)["points"] for c in range(1001)]
        self.assertTrue(all(a>=b for a,b in zip(points,points[1:])))

    def test_invalid_frequency_counts(self):
        for c,n in [(1,0),(-1,100),(1,-1),(True,100),(0.5,10),(1,1.0)]:
            with self.subTest(c=c,n=n),self.assertRaises(ValueError):
                score(c,n)

    def test_localization_does_not_change_calculation(self):
        mixed=score(10,1000)
        for locale in ("ta","ml","te","kn","en"):
            local=score(10,1000,locale=locale)
            for field in ("tier_id","points","count","sample_size","observed_share","upper_share","policy_id"):
                self.assertEqual(local[field],mixed[field])


class FrequencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_catalog = build_catalog(DATA)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.db=self.root/"rarity.sqlite3"
        self.catalog=copy.deepcopy(self.base_catalog)

    def vote(self, participant="player001",raw="Coimbatore",q=TN):
        return record(self.db,self.catalog,q,participant,raw)

    def freeze(self,q=TN):
        return freeze(self.db,self.catalog,q)

    def play(self,sid,participant="player001",raw="Coimbatore",locale="mixed"):
        return play(self.db,sid,participant,raw,locale=locale)

    def stats(self,q=TN):
        return stats(self.db,self.catalog,q)

    def test_no_seed_observations(self):
        initial=self.stats()
        self.assertEqual(initial["sample_size"],0)
        self.assertTrue(all(v==0 for v in initial["counts"].values()))

    def test_exact_and_alias_deduplicate_to_canonical_id(self):
        q="cinema-rajinikanth"
        one=self.vote("player001","Petta",q)
        two=self.vote("player001","Petta (2019)",q)
        three=self.vote("player002","Petta (2019)",q)
        self.assertEqual((one["record_status"],two["record_status"],three["record_status"]),
                         ("recorded","duplicate","recorded"))
        aid=one["answer"]["id"]
        self.assertEqual(self.stats(q)["counts"][aid],2)
        self.assertEqual(self.stats(q)["sample_size"],2)

    def test_second_answer_cannot_overwrite_vote(self):
        self.vote()
        result=self.vote(raw="Ariyalur")
        self.assertEqual(result["record_status"],"already_recorded")
        self.assertEqual(self.stats()["counts"]["tn-coimbatore"],1)
        self.assertEqual(self.stats()["counts"]["tn-ariyalur"],0)

    def test_invalid_unconfirmed_and_provisional_answers_do_not_count(self):
        for raw in ["Kovai","Coimbatoree","Mars","","!?"]:
            result=self.vote(raw=raw)
            self.assertEqual(result["record_status"],"not_recorded",raw)
        self.assertEqual(self.stats()["sample_size"],0)
        result=self.vote()
        self.assertEqual(result["record_status"],"recorded")

    def test_invalid_participant_and_question(self):
        for participant in ["", "a", "email@example.com","has spaces",None]:
            with self.subTest(participant=participant),self.assertRaises(ValueError):
                self.vote(participant)
        with self.assertRaises(ValueError):
            self.vote(q="missing-question")

    def test_separate_questions_and_shared_films(self):
        self.vote("player001","Thalapathi","cinema-rajinikanth")
        self.vote("player001","Thalapathi","cinema-mani-ratnam")
        for q in ("cinema-rajinikanth","cinema-mani-ratnam"):
            self.assertEqual(self.stats(q)["sample_size"],1)
        self.assertEqual(self.stats()["sample_size"],0)

    def test_same_version_source_change_isolated(self):
        self.vote()
        self.catalog["sources"]["tn-government"]["note"]="Synthetic change"
        self.assertEqual(self.stats()["sample_size"],0)
        self.assertEqual(self.vote()["record_status"],"recorded")
        self.assertEqual(self.stats()["sample_size"],1)

    def test_fingerprint_compatible_with_review_queue(self):
        q=next(q for q in self.catalog["questions"] if q["id"]==TN)
        self.assertEqual(fingerprint(self.catalog,q),question_fingerprint(self.catalog,q))

    def test_snapshot_frozen_counts_exclude_future_votes(self):
        self.vote()
        first=self.freeze()
        self.assertEqual(first["snapshot_id"],self.freeze()["snapshot_id"])
        self.vote("player002","Ariyalur")
        second=self.freeze()
        self.assertNotEqual(first["snapshot_id"],second["snapshot_id"])
        self.assertEqual(snapshot_info(self.db,first["snapshot_id"])["sample_size"],1)
        self.assertEqual(snapshot_info(self.db,second["snapshot_id"])["sample_size"],2)

    def test_first_play_uses_reference_before_own_vote(self):
        snap=self.freeze()["snapshot_id"]
        result=self.play(snap)
        self.assertEqual(result["status"],"accepted")
        self.assertEqual(result["rarity"]["sample_size"],0)
        self.assertEqual(result["rarity"]["count"],0)
        self.assertIsNone(result["rarity"]["points"])
        self.assertEqual(self.stats()["sample_size"],1)
        self.assertEqual(snapshot_info(self.db,snap)["sample_size"],0)

    def test_play_retries_same_canonical_once_with_localization(self):
        q="cinema-rajinikanth"
        sid=self.freeze(q)["snapshot_id"]
        a=self.play(sid,raw="Petta")
        b=self.play(sid,raw="Petta (2019)",locale="ml")
        self.assertEqual(b["play_status"],"duplicate")
        self.assertEqual(a["rarity"]["tier_id"],b["rarity"]["tier_id"])
        self.assertEqual(a["rarity"]["points"],b["rarity"]["points"])
        self.assertEqual(b["rarity"]["label_language"],"ml")
        self.assertEqual(self.stats(q)["sample_size"],1)

    def test_play_cannot_replace_accepted_pick(self):
        sid=self.freeze()["snapshot_id"]
        self.play(sid)
        blocked=self.play(sid,raw="Ariyalur")
        self.assertEqual(blocked["status"],"already_played")
        self.assertNotIn("rarity",blocked)
        self.assertEqual(self.stats()["sample_size"],1)

    def test_invalid_play_does_not_consume_pick(self):
        sid=self.freeze()["snapshot_id"]
        self.assertEqual(self.play(sid,raw="Kovai")["play_status"],"not_recorded")
        self.assertEqual(self.play(sid,raw="Coimbatoree")["status"],"confirm")
        self.assertEqual(self.stats()["sample_size"],0)
        self.assertEqual(self.play(sid)["play_status"],"recorded")

    def test_corrected_question_version_does_not_rewrite_old_matcher(self):
        old=self.freeze()["snapshot_id"]
        self.vote()
        q=next(q for q in self.catalog["questions"] if q["id"]==TN)
        q["version"]+=1
        a=next(a for a in q["answers"] if a["id"]=="tn-coimbatore")
        next(a for a in a["aliases"] if a["text"]=="Kovai")["basis"]="reviewed"
        new=self.freeze()["snapshot_id"]
        self.assertNotEqual(old,new)
        self.assertEqual(self.stats()["sample_size"],0)
        self.assertNotEqual(self.play(old,raw="Kovai")["status"],"accepted")
        self.assertEqual(self.play(new,raw="Kovai")["status"],"accepted")
        self.assertEqual(self.stats()["sample_size"],1)
        self.assertEqual(snapshot_info(self.db,old)["question_version"],1)

    def test_ranked_result_from_calibration_and_immutable_retry(self):
        for i in range(100):
            self.vote(f"sample{i:04d}","Coimbatore" if i<80 else "Ariyalur")
        snap=self.freeze()
        self.assertTrue(snap["ranked"])
        sid=snap["snapshot_id"]
        result=self.play(sid,"newplayer","Tiruppur",locale="kn")
        r=result["rarity"]
        self.assertEqual((r["count"],r["sample_size"],r["tier_id"],r["points"]),(0,100,"rare",500))
        self.assertEqual(self.stats()["sample_size"],101)
        next_snap=self.freeze()
        self.assertEqual(next_snap["sample_size"],101)
        retry=self.play(sid,"newplayer","Tiruppur",locale="te")
        self.assertEqual(retry["rarity"]["sample_size"],100)
        self.assertEqual(retry["rarity"]["points"],500)

    def test_concurrent_calibration_votes_deduplicate(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(lambda _: self.vote(),range(8)))
        self.assertEqual(sum(r["record_status"]=="recorded" for r in results),1)
        self.assertEqual(self.stats()["sample_size"],1)

    def test_concurrent_plays_only_one_accepted_pick(self):
        sid=self.freeze()["snapshot_id"]
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(lambda i: self.play(sid,raw="Coimbatore" if i%2==0 else "Ariyalur"),range(8)))
        self.assertEqual(sum(r["play_status"]=="recorded" for r in results),1)
        self.assertEqual(self.stats()["sample_size"],1)

    def test_participant_key_is_not_stored_as_raw_value(self):
        self.vote("opaque_test_identity")
        with closing(sqlite3.connect(self.db)) as connection, connection:
            key=connection.execute("SELECT participant_key FROM rarity_votes").fetchone()[0]
        self.assertNotEqual(key,"opaque_test_identity")
        self.assertEqual(len(key),64)
        self.assertNotIn(b"opaque_test_identity",self.db.read_bytes())

    def test_snapshot_integrity_and_unknown_id(self):
        sid=self.freeze()["snapshot_id"]
        with self.assertRaisesRegex(ValueError,"Unknown"):
            self.play("unknown")
        with closing(sqlite3.connect(self.db)) as connection, connection:
            connection.execute("UPDATE rarity_snapshots SET payload=? WHERE id=?",("{}",sid))
        with self.assertRaisesRegex(ValueError,"integrity"):
            self.play(sid)

    def test_cli_locale_and_play(self):
        base=[sys.executable,"-m","engine","--rarity-db",str(self.db)]
        def run(*args):
            return json.loads(subprocess.check_output(base+list(args),cwd=DATA.parent,encoding="utf-8"))
        self.assertEqual(run("rarity-tiers","--locale","ml")["tiers"][2]["label"],"അടിപൊളി, ചേട്ടാ!")
        receipt=run("rarity-record",TN,"player001","Coimbatore")
        self.assertEqual(receipt["record_status"],"recorded")
        snap=run("rarity-freeze",TN)
        result=run("rarity-play",snap["snapshot_id"],"player002","Ariyalur","--locale","te")
        self.assertEqual(result["rarity"]["label_language"],"te")
        self.assertEqual(result["rarity"]["sample_size"],1)
        self.assertEqual(run("rarity-stats",TN)["sample_size"],2)

    def test_cli_native_scripts_with_legacy_windows_encoding(self):
        # Reproduce the Windows pipe failure on every CI runner, regardless
        # of its system locale or Python UTF-8 mode.
        env = {**os.environ, "PYTHONUTF8":"0", "PYTHONIOENCODING":"cp1252"}
        base = [sys.executable, "-m", "engine", "--rarity-db", str(self.db), "rarity-tiers"]
        for locale in ("ta", "ml", "te", "kn"):
            with self.subTest(locale=locale):
                result = subprocess.run(base+["--locale",locale],cwd=DATA.parent,env=env,
                                        stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
                decoded = result.stdout.decode("utf-8")
                self.assertEqual(json.loads(decoded),tier_guide(locale))
                self.assertIn(tier_guide(locale)["tiers"][2]["label"],decoded)
