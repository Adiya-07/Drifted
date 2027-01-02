"""Private guest sessions and persistent fixed-window request budgets."""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path

TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}",re.ASCII)
SCHEMA = """
CREATE TABLE IF NOT EXISTS api_sessions (
    token_digest TEXT PRIMARY KEY,
    participant TEXT NOT NULL UNIQUE,
    created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS api_private (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS api_limits (
    scope TEXT NOT NULL,
    subject TEXT NOT NULL,
    window_start INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    count INTEGER NOT NULL,
    PRIMARY KEY(scope,subject,window_start)
);
CREATE INDEX IF NOT EXISTS api_limits_expiry ON api_limits(expires_at);
CREATE TABLE IF NOT EXISTS api_practice_seen (
    participant TEXT NOT NULL,
    question_id TEXT NOT NULL,
    last_dive INTEGER NOT NULL,
    PRIMARY KEY(participant, question_id)
);
"""
DEFAULT_LIMITS = {
    "create_ip": (20,3600),
    "create_global": (120,60),
    "read": (120,60),
    "write": (60,60),
    "report": (5,60),
}


class RateLimitExceeded(Exception):
    def __init__(self,retry_after):
        self.retry_after=retry_after


class GuestStore:
    def __init__(self,path,limits=None):
        self.path=Path(path)
        self.limits={**DEFAULT_LIMITS,**(limits or {})}
        if set(self.limits)!=set(DEFAULT_LIMITS) or any(
            type(n) is not int or type(s) is not int or n<1 or s<1 for n,s in self.limits.values()
        ):
            raise ValueError("Invalid request budgets")
        with self._connect():
            pass

    @contextmanager
    def _connect(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        connection=sqlite3.connect(self.path,timeout=15)
        try:
            connection.executescript(SCHEMA)
            with connection:
                yield connection
        finally:
            connection.close()

    @staticmethod
    def _digest(token):
        return hashlib.sha256(token.encode("ascii")).hexdigest()

    def _take(self,connection,scope,subject,now):
        limit,seconds=self.limits[scope]
        start=now-now%seconds
        end=start+seconds
        connection.execute("DELETE FROM api_limits WHERE expires_at<=?",(now,))
        row=connection.execute("SELECT count FROM api_limits WHERE scope=? AND subject=? AND window_start=?",
                               (scope,subject,start)).fetchone()
        if row is not None and row[0]>=limit:
            raise RateLimitExceeded(max(1,end-now))
        connection.execute("""INSERT INTO api_limits(scope,subject,window_start,expires_at,count)
                            VALUES(?,?,?,?,1) ON CONFLICT(scope,subject,window_start)
                            DO UPDATE SET count=count+1""",(scope,subject,start,end))

    def create(self,peer,now):
        """Return a bearer secret once; store only a hash and random player ID."""
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("INSERT OR IGNORE INTO api_private(key,value) VALUES('peer_key',?)",(secrets.token_hex(32),))
            key=bytes.fromhex(connection.execute("SELECT value FROM api_private WHERE key='peer_key'").fetchone()[0])
            peer_key=hmac.new(key,peer.encode("utf-8"),hashlib.sha256).hexdigest()
            self._take(connection,"create_global","all",now)
            self._take(connection,"create_ip",peer_key,now)
            token=secrets.token_urlsafe(32)
            participant=secrets.token_hex(16)
            connection.execute("INSERT INTO api_sessions(token_digest,participant,created_at) VALUES(?,?,?)",
                               (self._digest(token),participant,now))
        return token

    def authenticate(self,token):
        if not isinstance(token,str) or TOKEN_PATTERN.fullmatch(token) is None:
            return None
        with self._connect() as connection:
            row=connection.execute("SELECT participant FROM api_sessions WHERE token_digest=?",
                                   (self._digest(token),)).fetchone()
        return row[0] if row else None

    def consume(self,participant,scope,now):
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            self._take(connection,scope,participant,now)
            if scope=="report":
                self._take(connection,"write",participant,now)

    def rotate_practice(self, participant, choose):
        """Atomically reserve offered prompts, with no answer or rarity telemetry.

        Keep one row per question rather than an unbounded play history. A dive
        number (not wall clock time) orders consecutive and concurrent requests.
        """
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            if not connection.execute("SELECT 1 FROM api_sessions WHERE participant=?",
                                      (participant,)).fetchone():
                raise ValueError("Guest session expired")
            seen = dict(connection.execute(
                "SELECT question_id,last_dive FROM api_practice_seen WHERE participant=?",
                (participant,)))
            ids = choose(seen)
            if ids:
                dive = max(seen.values(), default=0) + 1
                connection.executemany("""INSERT INTO api_practice_seen
                    (participant,question_id,last_dive) VALUES(?,?,?)
                    ON CONFLICT(participant,question_id) DO UPDATE SET last_dive=excluded.last_dive""",
                    [(participant, qid, dive) for qid in ids])
            return ids

    def revoke(self,token):
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("""DELETE FROM api_practice_seen WHERE participant IN
                (SELECT participant FROM api_sessions WHERE token_digest=?)""", (self._digest(token),))
            connection.execute("DELETE FROM api_sessions WHERE token_digest=?",(self._digest(token),))
