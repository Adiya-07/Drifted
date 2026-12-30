"""Private, single-worker rooms. Only the final snapshot exposes scores."""
from secrets import choice, token_hex
from threading import RLock
from typing import Literal

from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from . import practice


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["host", "join", "start", "answer", "skip", "rematch", "leave"]
    code: str = Field(default="", max_length=6)
    name: str = Field(default="", max_length=18)
    pool: Literal["regional", "global"] = "regional"
    turn: str = Field(default="", max_length=32)
    answer: str = Field(default="", max_length=120)


class Room:
    def __init__(self, code, pool, host, name, now):
        self.code, self.pool, self.host = code, pool, host
        self.names = {host: name}
        self.last = now
        self.questions = []
        self.index = 0
        self.lock = RLock()

    def begin(self, questions, now):
        self.questions = questions
        self.index = 0
        self.contestants = self.names.copy()
        self.scores = dict.fromkeys(self.names, 0)
        self.next_turn(now + 3)

    def next_turn(self, start):
        self.start = start
        self.end = start + 25
        self.turn = token_hex(8)
        self.done = set()

    def advance(self, now):
        while self.index < len(self.questions) and now >= self.end:
            self.index += 1
            if self.index < len(self.questions):
                self.next_turn(self.end + 2)

    def snapshot(self, user, now):
        self.advance(now)
        view = dict(code=self.code, pool=self.pool, host=user == self.host,
                    players=list(self.names.values()))
        if not self.questions:
            return dict(view, phase="lobby")
        if self.index == len(self.questions):
            rows = sorted((dict(name=self.contestants[k], points=v, depth=v*10)
                           for k, v in self.scores.items()), key=lambda r: -r["points"])
            return dict(view, phase="final", results=rows)
        return dict(view, phase="play", turn=self.turn, number=self.index+1,
                    prompt=self.questions[self.index]["prompt"], locked=user in self.done,
                    count=len(self.done), starts_in=self.start-now, ends_in=self.end-now)


def install(app, prefix, player, db, catalog, mapping, study, clock):
    rooms = {}
    guard = RLock()

    def fail(message):
        return JSONResponse({"message": message}, status_code=409)

    def lookup(code, now):
        with guard:
            room = rooms.get(code)
            if room and now-room.last < 1800:
                return room

    @app.get(prefix+"/rooms/{code}")
    def poll(code: str, session: player):
        user, instant, _ = session
        now = instant.timestamp()
        room = lookup(code, now)
        if room:
            with room.lock:
                if user in room.names:
                    return room.snapshot(user, now)
        return fail("Room closed or expired.")

    @app.post(prefix+"/rooms")
    def change(body: Action, session: player):
        user, instant, _ = session
        now = instant.timestamp()
        action, name = body.action, " ".join(body.name.split())
        if action in ("host", "join") and (not name or not name.isprintable()):
            return fail("Enter a display name.")
        if action == "host":
            with guard:
                for key in list(rooms):
                    if now-rooms[key].last >= 1800:
                        del rooms[key]
                if len(rooms) >= 256:
                    return fail("Room limit reached.")
                while True:
                    code = "".join(choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6))
                    if code not in rooms:
                        break
                room = rooms[code] = Room(code, body.pool, user, name, now)
                return room.snapshot(user, now)
        room = lookup(body.code, now)
        if not room:
            return fail("Check the room code or host a new dive.")
        with room.lock:
            now = clock().timestamp()
            room.advance(now)
            if action == "join" and user not in room.names:
                if room.questions or len(room.names) >= 10:
                    return fail("This room is full or already diving.")
                if any(n.casefold() == name.casefold() for n in room.names.values()):
                    return fail("That name is taken.")
                room.names[user] = name
            if user not in room.names:
                return fail("Join the room first.")
            room.last = now
            if action == "leave":
                del room.names[user]
                if room.index < len(room.questions):
                    room.done.discard(user)
                    if len(room.done) == len(room.names):
                        room.end = min(room.end, now+0.8)
                if not room.names:
                    with guard:
                        rooms.pop(body.code, None)
                elif user == room.host:
                    room.host = next(iter(room.names))
                return {"phase": "left"}
            if action in ("start", "rematch"):
                if user != room.host or (action == "start" and len(room.names) < 2):
                    return fail("Only the host can start with at least two divers.")
                if action == "rematch" and room.questions and room.index == len(room.questions):
                    room.questions = []
                elif action == "start" and not room.questions:
                    questions = practice.prompts(db, catalog, now=instant, pool=room.pool, pool_mapping=mapping)
                    if len(questions) != 7:
                        return fail("This pool needs seven available prompts.")
                    room.begin(questions, clock().timestamp())
                else:
                    return fail("Room has already changed.")
            if action in ("answer", "skip"):
                if (room.index >= len(room.questions) or room.turn != body.turn
                        or user in room.done or now < room.start):
                    return fail("Turn closed or already answered.")
                if action == "answer":
                    if not body.answer.strip():
                        return fail("Enter an answer.")
                    result = practice.check_scored(db, catalog, room.questions[room.index]["question_id"],
                                                   body.answer, now=instant, study=study)
                    match = result["match"]
                    if match["status"] != "accepted":
                        return dict(room.snapshot(user, clock().timestamp()), retry=True,
                                    suggestions=[c.get("name") or c.get("answer", {}).get("name")
                                                 for c in match.get("candidates", [])][:3])
                    room.scores[user] += result["game_points"]
                room.done.add(user)
                if len(room.done) == len(room.names):
                    room.end = min(room.end, clock().timestamp()+0.8)
            return room.snapshot(user, clock().timestamp())
