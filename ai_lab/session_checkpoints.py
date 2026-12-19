"""Offline SQLite session lineage; callers supply authenticated tenant identity."""
import json
import sqlite3
from contextlib import closing
from uuid import uuid4


class SessionConflict(ValueError):
    pass


class SessionStore:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS sessions (
                tenant TEXT NOT NULL, id TEXT NOT NULL, version INTEGER NOT NULL,
                snapshot TEXT NOT NULL, parent TEXT, parent_version INTEGER,
                PRIMARY KEY (tenant, id))""")

    def create(self, tenant, snapshot):
        sid = uuid4().hex
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO sessions VALUES (?, ?, 0, ?, NULL, NULL)",
                       (tenant, sid, json.dumps(snapshot, allow_nan=False)))
        return sid

    def read(self, tenant, sid):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute(
                "SELECT version, snapshot, parent, parent_version FROM sessions WHERE tenant=? AND id=?",
                (tenant, sid)).fetchone()
        if row is None:
            raise SessionConflict("session unavailable")
        return row[0], json.loads(row[1]), row[2], row[3]

    def checkpoint(self, tenant, sid, expected_version, snapshot):
        with closing(sqlite3.connect(self.path)) as db, db:
            result = db.execute(
                "UPDATE sessions SET version=version+1, snapshot=? WHERE tenant=? AND id=? AND version=?",
                (json.dumps(snapshot, allow_nan=False), tenant, sid, expected_version))
            if result.rowcount != 1:
                raise SessionConflict("session unavailable or stale")
        return expected_version + 1

    def fork(self, tenant, sid, expected_version):
        child = uuid4().hex
        with closing(sqlite3.connect(self.path)) as db, db:
            result = db.execute("""INSERT INTO sessions
                SELECT tenant, ?, 0, snapshot, id, version FROM sessions
                WHERE tenant=? AND id=? AND version=?""",
                (child, tenant, sid, expected_version))
            if result.rowcount != 1:
                raise SessionConflict("session unavailable or stale")
        return child
