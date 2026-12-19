"""Local operation journal. Uncertain external effects require reconciliation."""
import hashlib
import json
import sqlite3
from contextlib import closing


class OperationConflict(ValueError):
    pass


class OperationJournal:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS operations (
                tenant TEXT NOT NULL, operation TEXT NOT NULL, fingerprint TEXT NOT NULL,
                state TEXT NOT NULL, result TEXT,
                PRIMARY KEY (tenant, operation))""")

    def claim(self, tenant, operation, request):
        if not all(type(v) is str and v for v in (tenant, operation)):
            raise OperationConflict("invalid operation identity")
        fingerprint = hashlib.sha256(json.dumps(request, sort_keys=True,
            separators=(",", ":"), allow_nan=False).encode()).hexdigest()
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("INSERT OR IGNORE INTO operations VALUES (?, ?, ?, 'pending', NULL)",
                                (tenant, operation, fingerprint))
            if cursor.rowcount == 1:
                return "claimed", None
            row = db.execute("SELECT fingerprint, state, result FROM operations WHERE tenant=? AND operation=?",
                             (tenant, operation)).fetchone()
            if row[0] != fingerprint:
                raise OperationConflict("operation identity conflict")
            return row[1], json.loads(row[2]) if row[2] is not None else None

    def complete(self, tenant, operation, result):
        """Only the trusted claimant may call this after confirmed success."""
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("UPDATE operations SET state='completed', result=? WHERE tenant=? AND operation=? AND state='pending'",
                                (json.dumps(result, allow_nan=False), tenant, operation))
            if cursor.rowcount != 1:
                raise OperationConflict("operation unavailable or already completed")


    def complete_matching(self, tenant, operation, request, result):
        """Complete an existing pending operation only for its exact identity.

        Caller must authenticate the session and confirm external success.
        This is identity binding, not a lease or claimant fencing mechanism.
        """
        fingerprint = hashlib.sha256(json.dumps(request, sort_keys=True,
            separators=(",", ":"), allow_nan=False).encode()).hexdigest()
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute(
                "UPDATE operations SET state='completed', result=? "
                "WHERE tenant=? AND operation=? AND fingerprint=? AND state='pending'",
                (json.dumps(result, allow_nan=False), tenant, operation, fingerprint))
            if cursor.rowcount != 1:
                raise OperationConflict("operation unavailable or identity conflict")
