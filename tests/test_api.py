"""HTTP contract and privacy tests; all player and frequency state is synthetic."""
import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime,timedelta,timezone
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from engine import daily,rarity,reviews
from engine.api import MAX_BODY,PREFIX,create_app
from engine.catalog import build_catalog
from engine.sessions import GuestStore,RateLimitExceeded

DATA=Path(__file__).resolve().parents[1]/"data"
NOW=datetime(2026,12,19,12,tzinfo=timezone.utc)
TN,RAJA="district-tn","cinema-ss-rajamouli"


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=build_catalog(DATA)

    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.game=self.root/"game.sqlite3"
        self.reviews=self.root/"reviews.sqlite3"
        self.sessions=self.root/"sessions.sqlite3"
        self.instant=NOW
        self.client=self.make_client()
        self.addCleanup(self.client.close)

    def make_client(self,**kwargs):
        return TestClient(create_app(data_dir=DATA,rarity_db=self.game,reviews_db=self.reviews,
                                     sessions_db=self.sessions,clock=lambda:self.instant,**kwargs))

    def new(self,client=None):
        response=(client or self.client).post(PREFIX+"/session")
        self.assertEqual(response.status_code,201,response.text)
        token=response.json()["token"]
        self.assertEqual(response.json()["token_type"],"Bearer")
        return {"Authorization":"Bearer "+token}

    def start(self,h,client=None,locale="mixed"):
        response=(client or self.client).post(PREFIX+"/daily/start",headers=h,json={"locale":locale})
        self.assertEqual(response.status_code,200,response.text)
        return response.json()

    def publish(self,ids=(TN,RAJA)):
        return daily.publish(self.game,self.catalog,question_ids=list(ids),now=self.instant,policy=daily.QUESTION_POLICY)

    def answer(self,h,card,pos=1,raw="Coimbatore",client=None,**extra):
        return (client or self.client).post(PREFIX+"/daily/answer",headers=h,json={
            "challenge_id":card["challenge_id"],"position":pos,"answer":raw,**extra})

    def skip(self,h,card,pos):
        return self.client.post(PREFIX+"/daily/pass",headers=h,json={
            "challenge_id":card["challenge_id"],"position":pos})

    def records(self,db,table):
        with closing(sqlite3.connect(db)) as con:
            return con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    def test_phase37_full_casual_dive_with_new_aliases_and_all_reward_levels(self):
        cases=[
            ("casual-fruits","Phalsa","kodi",100),
            ("casual-vegetables","broad beans","rare",50),
            ("casual-spices-herbs","thippili","deep_cut",75),
            ("casual-film-genres","Drama","familiar",25),
            ("casual-sports","Cricket","common",10),
            ("casual-indian-snacks","Sakinalu","kodi",100),
            ("casual-asia","Timor-Leste","kodi",100),
        ]
        daily.publish(self.game,self.catalog,question_ids=[c[0] for c in cases],now=self.instant)
        h=self.new()
        card=self.start(h)
        for i,(qid,raw,tier,points) in enumerate(cases,1):
            self.assertEqual(card["current_question"]["question_id"],qid)
            if qid=="casual-sports":
                typo=self.answer(h,card,i,"crikcet").json()
                self.assertEqual(typo["submission_status"],"unresolved")
                self.assertEqual(typo["match"]["status"],"confirm")
                self.assertEqual(typo["scorecard"]["deadline_at"],card["deadline_at"])
            response=self.answer(h,card,i,raw)
            self.assertEqual(response.status_code,200,response.text)
            result=response.json()
            self.assertEqual(result["submission_status"],"accepted")
            card=result["scorecard"]
            receipt=card["results"][-1]
            self.assertEqual(receipt["estimated_rarity"]["tier_id"],tier)
            self.assertEqual(receipt["estimated_rarity"]["policy_id"],"editorial-recognition-v2")
            self.assertEqual(receipt["game_points"],points)
            self.assertIsNone(receipt["rarity"]["points"])
            if i<len(cases):
                self.assertEqual(card["phase"],"reveal")
                self.assertIsNone(card["deadline_at"])
                next_response=self.client.post(PREFIX+"/daily/next",headers=h,json={
                    "challenge_id":card["challenge_id"],"position":i+1,"locale":"en"})
                self.assertEqual(next_response.status_code,200,next_response.text)
                card=next_response.json()
        self.assertEqual(card["status"],"completed")
        self.assertEqual(card["game_score"],460)
        self.assertEqual(card["estimated_answers"],7)
        self.assertIsNone(card["total_points"])
        self.assertEqual(self.records(self.game,"rarity_votes"),7)

    def test_regional_snack_alias_is_accepted_with_same_estimate(self):
        daily.publish(self.game,self.catalog,question_ids=["casual-indian-snacks"],now=self.instant)
        for raw in ("thattu vada set","Thattu Vadai Set"):
            h=self.new();card=self.start(h)
            r=self.answer(h,card,1,raw)
            self.assertEqual(r.status_code,200,r.text)
            data=r.json()
            self.assertEqual(data["submission_status"],"accepted")
            receipt=data["scorecard"]["results"][0]
            self.assertEqual(receipt["answer"]["name"],"Thattu Vadai Set")
            self.assertEqual(receipt["estimated_rarity"]["tier_id"],"deep_cut")
            self.assertEqual(receipt["game_points"],75)
            self.assertIsNone(receipt["rarity"]["points"])

    def test_unicycle_and_alias_award_the_same_provisional_trench_reward(self):
        daily.publish(self.game,self.catalog,question_ids=["casual-vehicles"],now=self.instant)
        for raw in ("unicycle", "one-wheeled bicycle"):
            h=self.new();card=self.start(h)
            r=self.answer(h,card,1,raw)
            self.assertEqual(r.status_code,200,r.text)
            data=r.json()
            self.assertEqual(data["submission_status"],"accepted")
            receipt=data["scorecard"]["results"][0]
            self.assertEqual(receipt["answer"]["name"],"Unicycle")
            self.assertEqual(receipt["estimated_rarity"]["tier_id"],"kodi")
            self.assertEqual(receipt["game_points"],100)
            self.assertIsNone(receipt["rarity"]["points"])

    def test_expanded_answer_bank_awards_verified_estimates(self):
        cases=[
            ("casual-vehicles","Recumbent bike","Recumbent bicycle","kodi",100),
            ("casual-indian-snacks","Kati roll","Kathi roll","rare",50),
            ("casual-drinks","Cortado","Cortado","kodi",100),
            ("casual-kitchen","Basting brush","Pastry brush","rare",50),
            ("casual-fruits","Eggfruit","Canistel","kodi",100),
            ("casual-sports","Gridiron football","American football","familiar",25),
            ("casual-indian-festivals","Panguni Uththiram","Panguni Uthiram","rare",50),
        ]
        daily.publish(self.game,self.catalog,question_ids=[c[0] for c in cases],now=self.instant)
        h=self.new();card=self.start(h)
        for i,(qid,raw,name,tier,points) in enumerate(cases,1):
            self.assertEqual(card["current_question"]["question_id"],qid)
            r=self.answer(h,card,i,raw)
            self.assertEqual(r.status_code,200,r.text)
            data=r.json();self.assertEqual(data["submission_status"],"accepted")
            card=data["scorecard"];receipt=card["results"][-1]
            self.assertEqual(receipt["answer"]["name"],name)
            self.assertEqual(receipt["estimated_rarity"]["tier_id"],tier)
            self.assertEqual(receipt["game_points"],points)
            self.assertIsNone(receipt["rarity"]["points"])
            if i<len(cases):
                response=self.client.post(PREFIX+"/daily/next",headers=h,json={
                    "challenge_id":card["challenge_id"],"position":i+1,"locale":"en"})
                self.assertEqual(response.status_code,200,response.text);card=response.json()
        self.assertEqual(card["game_score"],sum(c[4] for c in cases))
        self.assertEqual(card["status"],"completed")

    def test_health_openapi_and_endpoint_allowlist(self):
        self.assertEqual(self.client.get("/health").json(),{"status":"ok","api_version":"v1"})
        spec=self.client.get("/openapi.json")
        self.assertEqual(spec.status_code,200)
        paths=spec.json()["paths"]
        self.assertEqual(set(paths),{"/health",*[PREFIX+p for p in (
            "/session","/daily","/tiers","/daily/start","/daily/answer","/daily/pass",
            "/daily/next","/daily/report","/daily/scorecard","/history","/history/explore","/streak","/practice/themes","/practice/prompts","/practice/check","/practice/report",
            "/archive","/archive/start","/archive/check","/archive/report","/rooms","/rooms/{code}")]})
        self.assertIn("security",paths[PREFIX+"/daily/answer"]["post"])
        self.assertIn("security",paths[PREFIX+"/history"]["get"])
        self.assertIn("security",paths[PREFIX+"/history/explore"]["get"])
        self.assertIn("security",paths[PREFIX+"/archive"]["get"])
        self.assertIn("security",paths[PREFIX+"/practice/themes"]["get"])
        self.assertIn("security",paths[PREFIX+"/rooms"]["post"])
        self.assertIn("security",paths[PREFIX+"/rooms/{code}"]["get"])
        self.assertEqual(self.client.get(PREFIX+"/rooms/ABCDEF").status_code,401)
        self.assertEqual(self.client.post(PREFIX+"/rooms",json={"action":"host","name":"Guest","pool":"global"}).status_code,401)
        for route in ("/archive/start","/archive/check","/archive/report"):
            self.assertIn("security",paths[PREFIX+route]["post"])
        for path in ("/catalog","/admin","/rarity-stats","/reviews","/daily/publish","/answers"):
            self.assertEqual(self.client.get(PREFIX+path).status_code,404)

    def test_practice_is_read_only_and_excludes_current_daily(self):
        self.publish()
        h=self.new()
        endpoint=PREFIX+"/practice/prompts"
        self.assertEqual(self.client.get(endpoint).status_code,401)
        data=self.client.get(endpoint,headers=h).json()
        questions=data["questions"]
        self.assertEqual(len(questions),7)
        self.assertNotIn(TN,[q["question_id"] for q in questions])
        self.assertNotIn(RAJA,[q["question_id"] for q in questions])
        self.assertNotIn('"answers":',json.dumps(questions))
        self.assertNotIn('"aliases":',json.dumps(questions))
        self.assertNotIn('"counts":',json.dumps(questions))
        chosen=questions[0]["question_id"]
        raw=next(q for q in self.catalog["questions"] if q["id"]==chosen)["answers"][0]["name"]
        result=self.client.post(PREFIX+"/practice/check",headers=h,json={"question_id":chosen,"answer":raw})
        self.assertEqual(result.status_code,200,result.text)
        self.assertEqual(result.json()["match"]["status"],"accepted")
        self.assertNotIn("rarity",result.json()["match"])
        self.assertEqual(result.json()["points_basis"],"estimate")
        self.assertEqual(result.json()["game_points"],result.json()["estimated_rarity"]["points"]//10)
        self.assertIsNone(result.json()["rarity"]["points"])
        blocked=self.client.post(PREFIX+"/practice/check",headers=h,json={"question_id":TN,"answer":"Coimbatore"})
        self.assertEqual(blocked.status_code,409)
        self.assertEqual(self.records(self.game,"rarity_votes"),0)
        self.assertEqual(self.records(self.game,"daily_rounds"),0)

    def test_practice_measured_rarity_gradually_calibrates_estimate(self):
        self.publish()
        qid="cinema-rajinikanth"
        for i in range(100):
            rarity.record(self.game,self.catalog,qid,"sample%03d"%i,"Jailer")
        before=self.records(self.game,"rarity_votes")
        h=self.new()
        response=self.client.post(PREFIX+"/practice/check",headers=h,json={"question_id":qid,"answer":"Bhagya Debata"})
        self.assertEqual(response.status_code,200,response.text)
        result=response.json()
        self.assertEqual(result["points_basis"],"blended")
        self.assertEqual(result["game_points"],75)
        self.assertEqual(result["rarity"]["points"],500)
        self.assertIsNone(result["estimated_rarity"])
        self.assertEqual(self.records(self.game,"rarity_votes"),before)

    def test_new_daily_continue_is_authenticated_and_hides_next_prompt(self):
        daily.publish(self.game,self.catalog,question_ids=[TN,RAJA],now=self.instant)
        h=self.new()
        card=self.start(h)
        first=self.answer(h,card).json()["scorecard"]
        self.assertEqual(first["phase"],"reveal")
        self.assertEqual(first["game_score"],10)
        self.assertNotIn("current_question",first)
        self.assertNotIn(RAJA,json.dumps(first))
        body={"challenge_id":card["challenge_id"],"position":2}
        endpoint=PREFIX+"/daily/next"
        self.assertEqual(self.client.post(endpoint,json=body).status_code,401)
        self.instant+=timedelta(minutes=3)
        self.assertEqual(self.answer(h,card,pos=2,raw="Eega").status_code,409)
        opened=self.client.post(endpoint,headers=h,json=body)
        self.assertEqual(opened.status_code,200,opened.text)
        self.assertEqual(opened.json()["remaining_seconds"],25)
        self.assertEqual(opened.json()["current_question"]["question_id"],RAJA)
        self.instant+=timedelta(seconds=5)
        retry=self.client.post(endpoint,headers=h,json=body).json()
        self.assertEqual(retry["remaining_seconds"],20)
        self.assertEqual(self.records(self.game,"rarity_votes"),1)

    def test_scorecard_exposes_only_resolved_prompt_metadata(self):
        self.publish()
        h=self.new()
        card=self.start(h)
        self.assertEqual(card["current_question"]["category"],"geography")
        self.assertEqual(card["results"],[])
        answer=self.answer(h,card).json()["scorecard"]
        self.assertEqual(answer["results"][0]["prompt"],card["current_question"]["prompt"])
        self.assertEqual(answer["results"][0]["category"],"geography")
        self.instant+=timedelta(seconds=25)
        done=self.client.get(PREFIX+"/daily/scorecard",headers=h).json()
        self.assertEqual(done["results"][1]["outcome"],"timed_out")
        self.assertEqual(done["results"][1]["prompt"],answer["current_question"]["prompt"])
        self.assertIn("Drifted",done["share_text"])

    def test_guest_secret_is_random_and_not_stored_raw(self):
        a,b=self.new(),self.new()
        self.assertNotEqual(a,b)
        token=a["Authorization"].split()[1]
        with closing(sqlite3.connect(self.sessions)) as con:
            rows=con.execute("SELECT token_digest,participant FROM api_sessions").fetchall()
            private=con.execute("SELECT subject FROM api_limits").fetchall()
        self.assertEqual(len(rows),2)
        self.assertTrue(all(len(x[0])==64 and len(x[1])==32 for x in rows))
        self.assertNotIn(token,json.dumps(rows))
        self.assertNotIn("testclient",json.dumps(private))

    def test_missing_invalid_and_query_token_rejected(self):
        for headers,params in (({},{}),({"Authorization":"Bearer invalid"},{}),
                               ({"Authorization":"Basic "+"a"*43},{}),({"Authorization":"Bearer "+"z"*43},{}),
                               ({},{"token":self.new()["Authorization"].split()[1]})):
            response=self.client.get(PREFIX+"/streak",headers=headers,params=params)
            self.assertEqual(response.status_code,401,response.text)
            self.assertEqual(response.headers["www-authenticate"],"Bearer")

    def test_preview_is_public_and_does_not_publish(self):
        response=self.client.get(PREFIX+"/daily")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["status"],"not_published")
        self.assertEqual(response.json()["question_count"],7)
        self.assertIsNone(response.json()["duration_seconds"])
        self.assertEqual(response.json()["question_duration_seconds"],25)
        self.assertEqual(response.json()["timer_mode"],"question")
        self.assertNotIn("question_id",response.text)
        self.assertEqual(self.records(self.game,"daily_challenges"),0)

    def test_start_resume_and_no_future_questions(self):
        self.publish()
        a=self.new()
        card=self.start(a)
        self.assertEqual(card["current_question"]["question_id"],TN)
        self.assertEqual(card["remaining_seconds"],25)
        self.assertEqual(card["results"],[])
        for forbidden in ("Coimbatore",RAJA,"snapshot_id","aliases","answer_id","participant_key"):
            self.assertNotIn(forbidden,json.dumps(card))
        self.instant+=timedelta(seconds=7)
        resumed=self.start(a)
        self.assertEqual(resumed["remaining_seconds"],18)
        self.assertEqual(resumed["deadline_at"],card["deadline_at"])

    def test_isolation_and_query_spoof_does_not_select_other_player(self):
        self.publish()
        a,b=self.new(),self.new()
        ca=self.start(a)
        result=self.answer(a,ca).json()
        self.assertEqual(result["submission_status"],"accepted")
        cb=self.start(b)
        self.assertEqual(cb["challenge_id"],ca["challenge_id"])
        self.assertEqual(cb["resolved"],0)
        response=self.client.get(PREFIX+"/daily/scorecard",headers=b,params={"participant":"player001"})
        self.assertEqual(response.json()["resolved"],0)
        self.assertEqual(self.answer(b,cb,participant="player001").status_code,422)

    def test_rejected_typo_and_valid_answer_through_api(self):
        self.publish()
        a=self.new()
        card=self.start(a)
        for raw in ("Paris","Coimbator"):
            response=self.answer(a,card,raw=raw)
            self.assertEqual(response.json()["submission_status"],"unresolved")
            self.assertEqual(response.json()["scorecard"]["resolved"],0)
        r=self.answer(a,card)
        self.assertEqual(r.json()["submission_status"],"accepted")
        self.assertIsNone(r.json()["scorecard"]["total_points"])
        self.assertEqual(self.records(self.game,"rarity_votes"),1)

    def test_native_script_and_locale(self):
        self.publish([TN])
        h=self.new()
        card=self.start(h)
        # Existing native-script aliases are intentionally review-only.
        response=self.answer(h,card,raw="கோயம்புத்தூர்",locale="ml")
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()["submission_status"],"unresolved")
        report=self.client.post(PREFIX+"/daily/report",headers=h,json={
            "challenge_id":card["challenge_id"],"position":1,"answer":"கோயம்புத்தூர்"})
        self.assertEqual(report.status_code,201)
        self.assertEqual(reviews.list_reports(self.reviews)[0]["label"],"கோயம்புத்தூர்")
        response=self.answer(h,card,raw="Coimbatore",locale="ml")
        self.assertEqual(response.json()["submission_status"],"accepted")
        tier=response.json()["scorecard"]["results"][0]["rarity"]
        self.assertEqual(tier["locale"],"ml")
        self.assertIn("കാത്തിരിക്കൂ",tier["label"])

    def test_canonical_retry_and_pass_complete(self):
        self.publish()
        h=self.new()
        card=self.start(h)
        self.assertEqual(self.answer(h,card).json()["submission_status"],"accepted")
        self.assertEqual(self.answer(h,card).json()["submission_status"],"duplicate")
        self.assertEqual(self.answer(h,card,raw="Tiruppur").json()["submission_status"],"already_resolved")
        result=self.skip(h,card,2)
        self.assertEqual(result.json()["scorecard"]["status"],"completed")
        self.assertNotIn("Coimbatore",result.json()["scorecard"]["share_text"])
        self.assertEqual(self.client.get(PREFIX+"/streak",headers=h).json()["current_streak"],1)
        self.assertEqual(self.records(self.game,"rarity_votes"),1)

    def test_exact_timeout_and_no_client_clock_override(self):
        self.publish()
        h=self.new()
        card=self.start(h)
        self.instant+=timedelta(seconds=25)
        self.assertEqual(self.answer(h,card,now=NOW.isoformat()).status_code,422)
        response=self.answer(h,card)
        self.assertEqual(response.json()["submission_status"],"time_expired")
        self.assertEqual(response.json()["scorecard"]["timed_out"],1)
        self.assertEqual(response.json()["scorecard"]["current_question"]["position"],2)
        self.assertEqual(response.json()["scorecard"]["remaining_seconds"],25)
        self.assertEqual(self.records(self.game,"rarity_votes"),0)
        self.instant+=timedelta(seconds=25)
        self.assertEqual(self.start(h)["remaining_seconds"],0)

    def test_out_of_order_and_stale_challenge_conflicts(self):
        self.publish()
        h=self.new()
        card=self.start(h)
        r=self.answer(h,card,pos=2,raw="Eega")
        self.assertEqual(r.status_code,409)
        self.assertEqual(r.json()["error"]["code"],"out_of_order")
        self.instant+=timedelta(days=1)
        self.publish()
        self.start(h)
        r=self.answer(h,card)
        self.assertEqual(r.status_code,409)
        self.assertEqual(r.json()["error"]["code"],"stale_challenge")

    def test_report_acknowledgement_private_queue(self):
        self.publish()
        h=self.new()
        card=self.start(h)
        body={"challenge_id":card["challenge_id"],"position":1,"answer":"Unknown district",
              "source":"https://example.test/evidence","note":"Check spelling"}
        r=self.client.post(PREFIX+"/daily/report",headers=h,json=body)
        self.assertEqual(r.status_code,201,r.text)
        self.assertEqual(r.json()["status"],"submitted")
        for key in ("occurrences","state","report_id","note"):
            self.assertNotIn(key,r.json())
        report=reviews.list_reports(self.reviews)[0]
        self.assertEqual(report["question_id"],TN)
        self.assertEqual(self.start(h)["resolved"],0)

    def test_practice_reports_share_moderation_queue_without_votes(self):
        self.publish()
        h=self.new()
        url=PREFIX+"/practice/report"
        body={"question_id":"casual-fruits","answer":"Imaginary missing fruit"}
        self.assertEqual(self.client.post(url,json=body).status_code,401)
        r=self.client.post(url,headers=h,json=body)
        self.assertEqual(r.status_code,201,r.text)
        self.assertEqual(r.json()["status"],"submitted")
        self.assertNotIn("report_id",r.json())
        self.assertEqual(reviews.list_reports(self.reviews)[0]["question_id"],"casual-fruits")
        self.assertEqual(self.client.post(url,headers=h,json={**body,"answer":"Mango"}).status_code,400)
        self.assertEqual(self.client.post(url,headers=h,json={**body,"question_id":TN}).status_code,409)
        self.assertEqual(self.records(self.game,"rarity_votes"),0)
        self.assertEqual(self.records(self.game,"daily_rounds"),0)
        self.assertEqual(self.records(self.reviews,"reports"),1)

    def test_invalid_evidence_and_already_valid_report(self):
        self.publish()
        h=self.new()
        card=self.start(h)
        for extra in ({"answer":"Coimbatore"},{"answer":"Unknown","source":"http://example.test"}):
            r=self.client.post(PREFIX+"/daily/report",headers=h,json={
                "challenge_id":card["challenge_id"],"position":1,**extra})
            self.assertEqual(r.status_code,400,r.text)
            self.assertEqual(r.json()["error"]["code"],"invalid_report")

    def test_historical_scorecard_and_future_date_validation(self):
        self.publish([TN])
        h=self.new()
        card=self.start(h)
        self.answer(h,card)
        self.instant+=timedelta(days=1)
        past=self.client.get(PREFIX+"/daily/scorecard",headers=h,params={"date":card["date"]})
        self.assertEqual(past.json()["status"],"completed")
        future=self.client.get(PREFIX+"/daily/scorecard",headers=h,params={"date":"2027-01-01"})
        self.assertEqual(future.status_code,400)
        bad=self.client.get(PREFIX+"/daily/scorecard",headers=h,params={"date":"2026-02-30"})
        self.assertEqual(bad.status_code,400)

    def test_tier_guide_public_and_no_frequency_counts(self):
        r=self.client.get(PREFIX+"/tiers",params={"locale":"kn"})
        self.assertEqual(r.status_code,200)
        self.assertEqual(len(r.json()["tiers"]),5)
        self.assertNotIn("sample_size",r.text)
        self.assertEqual(self.client.get(PREFIX+"/tiers",params={"locale":"xx"}).status_code,422)

    def test_strict_payload_and_no_echo(self):
        self.publish()
        h=self.new()
        card=self.start(h)
        for extra in ({"position":"1"},{"position":True},{"answer":["Coimbatore"]},
                      {"answer":"a"*121},{"challenge_id":"bad"},{"locale":"xx"},
                      {"rarity":1000},{"player":"private-secret-example"}):
            r=self.answer(h,card,**extra)
            self.assertEqual(r.status_code,422,r.text)
            self.assertNotIn("private-secret-example",r.text)
        self.assertEqual(self.start(h)["resolved"],0)

    def test_content_type_body_limits_and_chunked_body(self):
        h=self.new()
        route=PREFIX+"/daily/start"
        self.assertEqual(self.client.post(route,headers=h,content=b"{"* (MAX_BODY+1)).status_code,413)
        self.assertEqual(self.client.post(route,headers={**h,"Content-Type":"text/plain"},content="{}").status_code,415)
        self.assertEqual(self.client.post(route,headers={**h,"Content-Type":"application/json"},content="{").status_code,422)
        def chunks():
            yield b"a"*4096
            yield b"b"*4096
            yield b"c"
        r=self.client.post(route,headers={**h,"Content-Type":"application/json"},content=chunks())
        self.assertEqual(r.status_code,413)

    def test_private_responses_uncacheable(self):
        for r in (self.client.post(PREFIX+"/session"),self.client.get(PREFIX+"/streak"),
                  self.client.get(PREFIX+"/daily"),self.client.get("/does-not-exist")):
            self.assertEqual(r.headers["cache-control"],"no-store")
            self.assertEqual(r.headers["x-content-type-options"],"nosniff")

    def test_sessions_and_deadline_survive_new_app(self):
        self.publish()
        h=self.new()
        first=self.start(h)
        self.instant+=timedelta(seconds=3)
        second=self.answer(h,first).json()["scorecard"]
        self.instant+=timedelta(seconds=9)
        with self.make_client() as other:
            card=self.start(h,client=other)
            self.assertEqual(card["resolved"],1)
            self.assertEqual(card["remaining_seconds"],16)
            self.assertEqual(second["deadline_at"],card["deadline_at"])

    def test_revoke_ends_token_access(self):
        h=self.new()
        self.assertEqual(self.client.delete(PREFIX+"/session",headers=h).json()["status"],"revoked")
        self.assertEqual(self.client.get(PREFIX+"/streak",headers=h).status_code,401)

    def test_rate_limit_read_and_write_persistent(self):
        self.publish()
        with self.make_client(limits={"write":(2,60),"read":(1,60)}) as c:
            h=self.new(c)
            card=self.start(h,c)
            self.assertEqual(self.answer(h,card,client=c).status_code,200)
            r=self.answer(h,card,client=c)
            self.assertEqual(r.status_code,429)
            self.assertGreater(int(r.headers["retry-after"]),0)
            self.assertEqual(c.get(PREFIX+"/streak",headers=h).status_code,200)
            self.assertEqual(c.get(PREFIX+"/streak",headers=h).status_code,429)
        with self.make_client(limits={"write":(2,60),"read":(1,60)}) as c:
            self.assertEqual(c.get(PREFIX+"/streak",headers=h).status_code,429)
            self.instant+=timedelta(minutes=1)
            self.assertEqual(c.get(PREFIX+"/streak",headers=h).status_code,200)

    def test_session_limit_ignores_forged_forwarded_headers(self):
        with self.make_client(limits={"create_ip":(1,60)}) as c:
            self.new(c)
            r=c.post(PREFIX+"/session",headers={"X-Forwarded-For":"203.0.113.42"})
            self.assertEqual(r.status_code,429)
            self.assertEqual(self.records(self.sessions,"api_sessions"),1)

    def test_report_rate_limit(self):
        self.publish()
        with self.make_client(limits={"report":(1,60)}) as c:
            h=self.new(c)
            card=self.start(h,c)
            body={"challenge_id":card["challenge_id"],"position":1,"answer":"Unknown district"}
            self.assertEqual(c.post(PREFIX+"/daily/report",headers=h,json=body).status_code,201)
            self.assertEqual(c.post(PREFIX+"/daily/report",headers=h,json=body).status_code,429)
            self.assertEqual(self.records(self.reviews,"reports"),1)

    def test_explicit_cors(self):
        with self.make_client(allowed_origins=["http://localhost:5173"]) as c:
            for origin,allowed in (("http://localhost:5173",True),("https://other.test",False)):
                r=c.options(PREFIX+"/daily/start",headers={"Origin":origin,
                    "Access-Control-Request-Method":"POST","Access-Control-Request-Headers":"authorization,content-type"})
                self.assertEqual("access-control-allow-origin" in r.headers,allowed)
                self.assertNotIn("access-control-allow-credentials",r.headers)
        with self.assertRaises(ValueError):
            create_app(data_dir=DATA,sessions_db=self.sessions,allowed_origins=["*"])

    def test_private_store_errors_are_sanitized(self):
        h=self.new()
        with patch("engine.api.daily.start",side_effect=sqlite3.OperationalError("/private/path")):
            r=self.client.post(PREFIX+"/daily/start",headers=h)
        self.assertEqual(r.status_code,503)
        self.assertNotIn("/private/path",r.text)

    def test_concurrent_session_creation_bounded(self):
        store=GuestStore(self.sessions,{"create_ip":(3,60)})
        def create(_):
            try:
                return store.create("test-peer",int(NOW.timestamp()))
            except RateLimitExceeded:
                return None
        with ThreadPoolExecutor(max_workers=8) as pool:
            tokens=[t for t in pool.map(create,range(8)) if t]
        self.assertEqual(len(set(tokens)),3)
        self.assertEqual(self.records(self.sessions,"api_sessions"),3)

if __name__=="__main__":
    unittest.main()
