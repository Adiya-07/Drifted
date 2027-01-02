"""Drifted's versioned, local-playtest HTTP API.

Launch with: python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
The engine and SQLite stores remain the sole scoring authority.
"""
import hmac
import logging
import mimetypes
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Security
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import archive, daily, explore, history, practice, rarity, dataset_lab, pools
from .catalog import build_catalog
from .sessions import GuestStore, RateLimitExceeded

PREFIX="/api/v1"
MAX_BODY=8192
Locale=Literal["mixed","ta","ml","te","kn","en"]
LOG=logging.getLogger(__name__)
bearer=HTTPBearer(auto_error=False)


def error_response(status,code,message,headers=None):
    return JSONResponse({"error":{"code":code,"message":message}},status_code=status,
                        headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff",**(headers or {})})


class RequestGuard:
    """Bound buffered request bodies before parsing; never cache private results."""
    def __init__(self,app):
        self.app=app

    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":
            return await self.app(scope,receive,send)

        async def guarded_send(message):
            if message["type"]=="http.response.start":
                headers=[(k,v) for k,v in message.get("headers",[]) if k.lower() not in
                         {b"cache-control",b"x-content-type-options",b"referrer-policy"}]
                headers.extend([(b"cache-control",b"no-store"),(b"x-content-type-options",b"nosniff"),
                                (b"referrer-policy",b"no-referrer")])
                message={**message,"headers":headers}
            await send(message)

        if scope["method"] in {"POST","PUT","PATCH","DELETE"}:
            headers=dict(scope.get("headers",[]))
            length=headers.get(b"content-length")
            if length is not None:
                try:
                    length=int(length)
                    if length<0:
                        raise ValueError
                except ValueError:
                    return await error_response(400,"bad_request","Invalid request length.")(scope,receive,guarded_send)
                if length>MAX_BODY:
                    return await error_response(413,"body_too_large","Request body is too large.")(scope,receive,guarded_send)
            chunks=[]
            size=0
            while True:
                event=await receive()
                if event["type"]=="http.disconnect":
                    return
                chunk=event.get("body",b"")
                size+=len(chunk)
                if size>MAX_BODY:
                    return await error_response(413,"body_too_large","Request body is too large.")(scope,receive,guarded_send)
                if chunk:
                    chunks.append(chunk)
                if not event.get("more_body",False):
                    break
            media=headers.get(b"content-type",b"").split(b";",1)[0].strip().lower()
            if size and media!=b"application/json":
                return await error_response(415,"unsupported_media_type","Use application/json.")(scope,receive,guarded_send)

            delivered=False
            async def replay():
                nonlocal delivered
                if not delivered:
                    delivered=True
                    return {"type":"http.request","body":b"".join(chunks),"more_body":False}
                return await receive()
            return await self.app(scope,replay,guarded_send)
        return await self.app(scope,receive,guarded_send)


class StrictBody(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)


class StartBody(StrictBody):
    locale: Locale="mixed"


class PositionBody(StrictBody):
    challenge_id: str=Field(pattern=r"^[a-f0-9]{64}$",min_length=64,max_length=64)
    position: int=Field(ge=1,le=daily.MAX_QUESTIONS)


class PassBody(PositionBody):
    locale: Locale="mixed"


class AnswerBody(PassBody):
    answer: str=Field(min_length=1,max_length=120)


class ArchiveStartBody(StrictBody):
    date: str=Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


class ArchiveAnswerBody(AnswerBody):
    date: str=Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


class ArchiveReportBody(ArchiveAnswerBody):
    source: str=Field(default="",max_length=2048)
    note: str=Field(default="",max_length=500)


class PracticeBody(StrictBody):
    question_id: str=Field(min_length=1,max_length=120)
    answer: str=Field(min_length=1,max_length=120)


class PracticeReportBody(PracticeBody):
    source: str=Field(default="",max_length=2048)
    note: str=Field(default="",max_length=500)


class ReportBody(PositionBody):
    answer: str=Field(min_length=1,max_length=120)
    source: str=Field(default="",max_length=2048)
    note: str=Field(default="",max_length=500)


def _setting(value,env,default):
    return Path(value if value is not None else os.environ.get(env,default))


def create_app(*,data_dir=None,rarity_db=None,reviews_db=None,sessions_db=None,
               allowed_origins=None,clock=None,limits=None,lab_token=None,practice_data_dir=None,practice_study_loader=None,practice_expansion=False):
    """Configure private stores on the server, never through request fields."""
    data=_setting(data_dir,"TEAKADAI_DATA",Path(__file__).resolve().parent.parent/"data")
    game_db=_setting(rarity_db,"TEAKADAI_RARITY_DB","build/rarity.sqlite3")
    review_db=_setting(reviews_db,"TEAKADAI_REVIEWS_DB","build/reviews.sqlite3")
    session_path=_setting(sessions_db,"TEAKADAI_SESSIONS_DB","build/sessions.sqlite3")
    catalog=build_catalog(data)
    practice_catalog = catalog
    if practice_data_dir is not None:
        practice_catalog = build_catalog(Path(practice_data_dir))
        practice_catalog["daily_catalog"] = catalog
    pool_mapping = pools.load(Path(practice_data_dir) if practice_data_dir is not None else data, practice_catalog)
    if practice_data_dir is not None and pool_mapping is not None:
        from . import explore_aliases, explore_challenges, explore_match
        explore_aliases.apply(practice_catalog)
        if practice_expansion:
            from . import geography
            geography.align_legacy(practice_catalog)
        pool_mapping = explore_challenges.extend(practice_catalog, pool_mapping)
        if practice_expansion:
            from . import global_content
            pool_mapping = global_content.extend(practice_catalog, pool_mapping)
            from . import global_expansion
            global_expansion.apply(practice_catalog, pool_mapping)
            geography.extend(practice_catalog, pool_mapping)
            from . import everyday
            everyday.extend(practice_catalog, pool_mapping)
            from . import explore_review
            explore_review.apply(practice_catalog)
            practice_catalog["_casual_global"] = True
        explore_match.attach(practice_catalog)
    study = practice_study_loader(practice_catalog) if practice_data_dir is not None and practice_study_loader else {}
    lab_secret = lab_token if lab_token is not None else os.environ.get("DRIFTED_DATASET_LAB_TOKEN", "")
    if lab_secret and (not isinstance(lab_secret, str) or len(lab_secret) < 24 or not lab_secret.isascii()):
        raise ValueError("Dataset Lab token must contain at least 24 ASCII characters")
    store=GuestStore(session_path,limits)
    app=FastAPI(title="Drifted API",version="1.0.0",docs_url="/docs",redoc_url=None)
    app.add_middleware(RequestGuard)
    origins=allowed_origins if allowed_origins is not None else [
        o.strip() for o in os.environ.get("TEAKADAI_ORIGINS","").split(",") if o.strip()]
    if isinstance(origins,str) or any(not isinstance(o,str) or not o.startswith(("http://","https://"))
                                      or "*" in o or o.endswith("/") for o in origins):
        raise ValueError("Use exact HTTP(S) origins without trailing slashes")
    if origins:
        app.add_middleware(CORSMiddleware,allow_origins=origins,allow_methods=["GET","POST","DELETE"],
                           allow_headers=["Authorization","Content-Type"],allow_credentials=False,
                           expose_headers=["Retry-After"])

    def now():
        value=clock() if clock is not None else datetime.now(timezone.utc)
        if not isinstance(value,datetime) or value.utcoffset() is None:
            raise RuntimeError("Server clock must return an aware datetime")
        return value

    def decorate(result,instant):
        return {**result,"server_time":instant.astimezone(timezone.utc).isoformat()}

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request,exc):
        # Pydantic may include raw input in its usual error output. Never echo it.
        return error_response(422,"validation_error","Invalid request fields.")

    @app.exception_handler(RateLimitExceeded)
    async def limited(request,exc):
        return error_response(429,"rate_limited","Too many requests. Please try again shortly.",
                              {"Retry-After":str(exc.retry_after)})

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request,exc):
        if exc.status_code==401:
            return error_response(401,"unauthorized","A valid guest session is required.",{"WWW-Authenticate":"Bearer"})
        if exc.status_code==404:
            return error_response(404,"not_found","Endpoint not found.")
        if exc.status_code==405:
            return error_response(405,"method_not_allowed","Method not allowed.",exc.headers)
        return error_response(exc.status_code,"request_error","Request could not be completed.",exc.headers)

    @app.exception_handler(sqlite3.Error)
    @app.exception_handler(OSError)
    async def store_error(request,exc):
        LOG.error("Private store error: %s",type(exc).__name__)
        return error_response(503,"service_unavailable","Game service is temporarily unavailable.")

    @app.exception_handler(ValueError)
    async def domain_error(request,exc):
        # Explicit engine conflicts are safe to describe; unexpected integrity
        # or data errors are not evidence of a player error, and stay private.
        known={
            "Start today's round first":("round_not_started",409,"Start today's round first."),
            "Challenge is not today's active challenge":("stale_challenge",409,"This challenge is no longer active."),
            "Resolve the current question first":("out_of_order",409,"Resolve the current question first."),
            "Question position is outside this challenge":("invalid_position",400,"Question position is outside this challenge."),
            "Reports must target the unresolved current question":("invalid_report",409,"Report the unresolved current question."),
            "Only unresolved, valid answers can be reported":("invalid_report",400,"Only unresolved, valid answers can be reported."),
            "Unknown Explore pool":("unknown_pool",400,"Unknown Explore pool."),
            "Explore pool inventory is unavailable":("pool_unavailable",409,"Explore pool inventory is unavailable."),
            "Unknown practice theme":("unknown_theme",400,"Unknown practice theme."),
            "Guest session expired":("unauthorized",401,"A valid guest session is required."),
            "Practice prompt is unavailable":("practice_unavailable",409,"This practice prompt is unavailable. Start a new practice dive."),
            "Answer exploration opens after the daily closes":("exploration_locked",409,"Answer exploration opens after the daily closes."),
            "Completed dive not found":("dive_not_found",404,"Completed dive not found."),
            "Archive opens only after a daily closes":("archive_locked",409,"Only past dates can be replayed."),
            "Archive date is unavailable":("archive_unavailable",404,"No dive exists for this date."),
            "Open this archive dive first":("archive_stale",409,"Open this archive dive again."),
            "Future scorecards are unavailable":("future_scorecard",400,"Future scorecards are unavailable."),
            "Use a date in YYYY-MM-DD format":("invalid_date",400,"Use a date in YYYY-MM-DD format."),
        }
        if str(exc) == "Unknown lab question":
            return error_response(404,"not_found","Question not found.")
        if str(exc) in known:
            code,status,message=known[str(exc)]
            return error_response(status,code,message)
        # Review input validation has a restricted, fixed message family.
        if str(exc).startswith(("Invalid answer;","Invalid note;","Invalid evidence","Evidence URL","Evidence must")):
            return error_response(400,"invalid_report","Invalid report answer, note, or evidence URL.")
        LOG.error("Unexpected game value error")
        return error_response(500,"internal_error","The game could not complete this request.")

    @app.exception_handler(Exception)
    async def unexpected(request,exc):
        LOG.error("Unexpected API failure: %s",type(exc).__name__)
        return error_response(500,"internal_error","The game could not complete this request.")

    def identity(request: Request,credentials: Annotated[HTTPAuthorizationCredentials|None,Security(bearer)]):
        token=credentials.credentials if credentials and credentials.scheme.lower()=="bearer" else None
        participant=store.authenticate(token)
        if participant is None:
            raise HTTPException(401)
        instant=now()
        scope="report" if request.url.path in {PREFIX+"/daily/report",PREFIX+"/practice/report",PREFIX+"/archive/report"} else ("read" if request.method=="GET" else "write")
        store.consume(participant,scope,int(instant.timestamp()))
        return participant,instant,token

    Player=Annotated[tuple,Depends(identity)]

    @app.get("/health")
    def health():
        return {"status":"ok","api_version":"v1"}

    @app.post(PREFIX+"/session",status_code=201)
    def session(request:Request,body:StrictBody|None=None):
        instant=now()
        # Use the actual socket peer, not caller-supplied forwarding headers.
        peer=request.client.host if request.client else "unknown"
        token=store.create(peer,int(instant.timestamp()))
        return decorate({"token":token,"token_type":"Bearer"},instant)

    @app.delete(PREFIX+"/session")
    def revoke(player:Player):
        _,instant,token=player
        store.revoke(token)
        return decorate({"status":"revoked"},instant)

    @app.get(PREFIX+"/daily")
    def today():
        instant=now()
        result=daily.today(game_db,now=instant)
        if result["status"]=="not_published":
            # Preview the planned length without publishing or disclosing IDs.
            result["question_count"]=len(daily.planned_questions(game_db,catalog,result["date"]))
            result["duration_seconds"]=None
            result["timer_mode"]="question"
            result["reveal_mode"]=True
            result["question_duration_seconds"]=daily.QUESTION_DURATION
        return decorate(result,instant)

    @app.get(PREFIX+"/tiers")
    def tiers(locale:Locale="mixed"):
        return rarity.tier_guide(locale)

    @app.post(PREFIX+"/daily/start")
    def start(player:Player,body:StartBody|None=None):
        participant,instant,_=player
        return decorate(daily.start(game_db,catalog,participant,locale=(body or StartBody()).locale,now=instant),instant)

    @app.post(PREFIX+"/daily/next")
    def next_prompt(body:PassBody,player:Player):
        participant,instant,_=player
        return decorate(daily.advance(game_db,body.challenge_id,participant,body.position,
                                      locale=body.locale,now=instant),instant)

    @app.post(PREFIX+"/daily/answer")
    def answer(body:AnswerBody,player:Player):
        participant,instant,_=player
        return decorate(daily.answer(game_db,body.challenge_id,participant,body.position,body.answer,
                                     locale=body.locale,now=instant),instant)

    @app.post(PREFIX+"/daily/pass")
    def skip(body:PassBody,player:Player):
        participant,instant,_=player
        return decorate(daily.pass_question(game_db,body.challenge_id,participant,body.position,
                                            locale=body.locale,now=instant),instant)

    @app.post(PREFIX+"/daily/report",status_code=201)
    def report(body:ReportBody,player:Player):
        participant,instant,_=player
        receipt=daily.report(game_db,review_db,body.challenge_id,participant,body.position,body.answer,
                             source=body.source,note=body.note,now=instant)
        # Shared moderation IDs, counts and states are operator-only.
        return decorate({"status":"submitted","question_version":receipt["question_version"]},instant)

    @app.get(PREFIX+"/daily/scorecard")
    def scorecard(player:Player,date:Annotated[str|None,Query(pattern=r"^\d{4}-\d{2}-\d{2}$")]=None,
                  locale:Locale="mixed"):
        participant,instant,_=player
        return decorate(daily.scorecard(game_db,participant,date,locale=locale,now=instant),instant)

    from . import rooms
    rooms.install(app, PREFIX, Player, game_db, practice_catalog, pool_mapping, study, now)

    @app.get(PREFIX+"/practice/themes")
    def practice_themes(player:Player,pool:Annotated[str|None,Query(max_length=16)]=None):
        _,instant,_=player
        return decorate({"themes":practice.themes(game_db,practice_catalog,now=instant,pool=pool,pool_mapping=pool_mapping)},instant)

    @app.get(PREFIX+"/practice/prompts")
    def practice_prompts(player:Player,theme:Annotated[str|None,Query(max_length=32)]=None,
                         pool:Annotated[str|None,Query(max_length=16)]=None):
        participant,instant,_=player
        return decorate({"questions":practice.prompts(game_db,practice_catalog,now=instant,theme=theme,pool=pool,pool_mapping=pool_mapping,
            rotation=lambda choose: store.rotate_practice(participant,choose))},instant)

    @app.post(PREFIX+"/practice/check")
    def practice_check(body:PracticeBody,player:Player):
        _,instant,_=player
        return decorate(practice.check_scored(game_db,practice_catalog,body.question_id,body.answer,now=instant,study=study),instant)

    @app.post(PREFIX+"/practice/report",status_code=201)
    def practice_report(body:PracticeReportBody,player:Player):
        _,instant,_=player
        receipt=practice.report(game_db,review_db,practice_catalog,body.question_id,body.answer,
                                source=body.source,note=body.note,now=instant)
        return decorate({"status":"submitted","question_version":receipt["question_version"]},instant)

    @app.get(PREFIX+"/archive")
    def archive_dates(player:Player, before:Annotated[str|None,Query(pattern=r"^\d{4}-\d{2}-\d{2}$")]=None):
        _,instant,_=player
        return decorate(archive.list_dates(game_db,before=before,now=instant),instant)

    @app.post(PREFIX+"/archive/start")
    def archive_start(body:ArchiveStartBody,player:Player):
        _,instant,_=player
        return decorate(archive.start(game_db,catalog,body.date,now=instant),instant)

    @app.post(PREFIX+"/archive/check")
    def archive_check(body:ArchiveAnswerBody,player:Player):
        _,instant,_=player
        return decorate(archive.check(game_db,body.date,body.challenge_id,body.position,body.answer,
                                      locale=body.locale,now=instant),instant)

    @app.post(PREFIX+"/archive/report",status_code=201)
    def archive_report(body:ArchiveReportBody,player:Player):
        _,instant,_=player
        receipt=archive.report(game_db,review_db,body.date,body.challenge_id,body.position,body.answer,
                               source=body.source,note=body.note,now=instant)
        return decorate({"status":"submitted","question_version":receipt["question_version"]},instant)

    @app.get(PREFIX+"/history/explore")
    def explore_dive(player:Player,date:Annotated[str,Query(pattern=r"^\d{4}-\d{2}-\d{2}$")]):
        participant,instant,_=player
        return decorate(explore.explore(game_db,participant,date,now=instant),instant)

    @app.get(PREFIX+"/history")
    def dive_history(player:Player,
                     limit:Annotated[int,Query(ge=1,le=history.MAX_LIMIT)]=history.DEFAULT_LIMIT,
                     before:Annotated[str|None,Query(pattern=r"^\d{4}-\d{2}-\d{2}$")]=None):
        participant,instant,_=player
        return decorate(history.history(game_db,participant,limit=limit,before=before,now=instant),instant)

    @app.get(PREFIX+"/streak")
    def streak(player:Player):
        participant,instant,_=player
        return decorate(daily.streak(game_db,participant,now=instant),instant)

    # Normalize module and image MIME types across Windows and Linux.
    mimetypes.add_type("text/javascript", ".mjs")
    mimetypes.add_type("image/webp", ".webp")
    frontend = Path(__file__).resolve().parent.parent / "frontend"
    app.mount("/static", StaticFiles(directory=frontend), name="static")
    app.mount("/frontend", StaticFiles(directory=frontend), name="frontend")

    # Operator-only surface. The public guest token cannot authorize it.
    # Require an explicit secret, actual loopback peer and local Host header.
    # Never enable on a public deployment or run behind a proxy.
    if lab_secret:
        lab = dataset_lab.Lab(practice_catalog, review_db)
        operator_dir = frontend.parent / "operator"

        def local_request(request: Request):
            if (not request.client or request.client.host not in {"127.0.0.1", "::1"}
                    or request.url.hostname not in {"localhost", "127.0.0.1", "::1"}):
                raise HTTPException(404)

        def operator(request: Request, credentials: Annotated[HTTPAuthorizationCredentials|None, Security(bearer)]):
            local_request(request)
            token = credentials.credentials if credentials else ""
            if not hmac.compare_digest(token.encode("utf-8"), lab_secret.encode("ascii")):
                raise HTTPException(401)

        Operator = Annotated[None, Depends(operator)]

        @app.get("/lab", include_in_schema=False)
        def lab_page(request: Request):
            local_request(request)
            return FileResponse(operator_dir / "lab.html")

        @app.get("/lab-assets/{asset}", include_in_schema=False)
        def lab_asset(asset: str, request: Request):
            local_request(request)
            if asset not in {"lab.css", "lab.mjs"}:
                raise HTTPException(404)
            return FileResponse(operator_dir / asset)

        @app.get(PREFIX+"/lab/questions", include_in_schema=False)
        def lab_questions(_: Operator):
            return lab.questions()

        @app.post(PREFIX+"/lab/check", include_in_schema=False)
        def lab_check(body: PracticeBody, _: Operator):
            return lab.check(body.question_id, body.answer)

        @app.post(PREFIX+"/lab/report", status_code=201, include_in_schema=False)
        def lab_report(body: PracticeReportBody, _: Operator):
            return lab.report(body.question_id, body.answer, source=body.source, note=body.note)

    @app.get("/", include_in_schema=False)
    def game_page():
        return FileResponse(frontend.parent / "index.html")

    return app
