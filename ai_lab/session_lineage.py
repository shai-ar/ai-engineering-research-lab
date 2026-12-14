"""Offline tenant-scoped session snapshots; caller must authenticate tenant."""
import json
import sqlite3
from contextlib import closing
from uuid import uuid4


class SessionConflict(Exception):
    """Missing, inaccessible or stale session."""


class SessionStore:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS sessions (
                tenant TEXT NOT NULL, id TEXT NOT NULL, version INTEGER NOT NULL,
                state TEXT NOT NULL, parent TEXT, parent_version INTEGER,
                PRIMARY KEY (tenant, id))""")

    @staticmethod
    def _tenant(tenant):
        if not isinstance(tenant, str) or not tenant.strip():
            raise SessionConflict("invalid tenant")

    @staticmethod
    def _sid(sid):
        if not isinstance(sid, str) or len(sid) != 32 or any(c not in "0123456789abcdef" for c in sid):
            raise SessionConflict("invalid session identifier")

    @staticmethod
    def _validate_json(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if not isinstance(key, str):
                    raise ValueError("state keys must be strings")
                SessionStore._validate_json(item)
        elif isinstance(value, list):
            for item in value:
                SessionStore._validate_json(item)
        elif type(value) not in (str, int, float, bool, type(None)):
            raise ValueError("state must contain JSON values")

    @staticmethod
    def _encode(state):
        if not isinstance(state, dict):
            raise ValueError("state must be an object")
        try:
            SessionStore._validate_json(state)
        except RecursionError:
            raise ValueError("state nesting is invalid") from None
        return json.dumps(state, allow_nan=False, sort_keys=True)

    def create(self, tenant, state):
        self._tenant(tenant)
        sid = uuid4().hex
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO sessions VALUES (?, ?, 0, ?, NULL, NULL)",
                       (tenant, sid, self._encode(state)))
        return sid

    def resume(self, tenant, sid):
        self._tenant(tenant)
        self._sid(sid)
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT version, state, parent, parent_version FROM sessions WHERE tenant=? AND id=?",
                             (tenant, sid)).fetchone()
        if row is None:
            raise SessionConflict("session unavailable")
        return row[0], json.loads(row[1]), row[2], row[3]

    def checkpoint(self, tenant, sid, expected_version, state):
        self._tenant(tenant)
        self._sid(sid)
        if type(expected_version) is not int or not 0 <= expected_version < 2**63 - 1:
            raise SessionConflict("invalid version")
        with closing(sqlite3.connect(self.path)) as db, db:
            result = db.execute("UPDATE sessions SET version=version+1, state=? WHERE tenant=? AND id=? AND version=?",
                                (self._encode(state), tenant, sid, expected_version))
            if result.rowcount != 1:
                raise SessionConflict("session unavailable or stale")
        return expected_version + 1

    def fork(self, tenant, sid, expected_version):
        self._tenant(tenant)
        self._sid(sid)
        if type(expected_version) is not int or not 0 <= expected_version < 2**63 - 1:
            raise SessionConflict("invalid version")
        child = uuid4().hex
        with closing(sqlite3.connect(self.path)) as db, db:
            result = db.execute("""INSERT INTO sessions
                SELECT tenant, ?, 0, state, id, version FROM sessions
                WHERE tenant=? AND id=? AND version=?""",
                (child, tenant, sid, expected_version))
            if result.rowcount != 1:
                raise SessionConflict("session unavailable or stale")
        return child
