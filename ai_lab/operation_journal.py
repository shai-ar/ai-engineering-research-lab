"""Local operation journal. Uncertain external effects require reconciliation."""
import hashlib
import json
import sqlite3
from contextlib import closing


class OperationConflict(ValueError):
    pass


def _fingerprint(request):
    return hashlib.sha256(json.dumps(request, sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _validate_identity(tenant, operation):
    if not all(type(v) is str and v for v in (tenant, operation)):
        raise OperationConflict("invalid operation identity")


def _validate_epoch(epoch):
    # SQLite INTEGER is signed 64-bit. Reserve room for a recovery increment.
    if type(epoch) is not int or not 1 <= epoch < (1 << 63):
        raise OperationConflict("invalid claimant epoch")


class OperationJournal:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            # Serialize schema inspection/migration with other initializers.
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS operations (
                tenant TEXT NOT NULL, operation TEXT NOT NULL, fingerprint TEXT NOT NULL,
                state TEXT NOT NULL, result TEXT, claimant_epoch INTEGER,
                PRIMARY KEY (tenant, operation))""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(operations)")}
            if "claimant_epoch" not in columns:
                db.execute("ALTER TABLE operations ADD COLUMN claimant_epoch INTEGER")

    def _claim(self, tenant, operation, request, *, fenced):
        _validate_identity(tenant, operation)
        fingerprint = _fingerprint(request)
        epoch = 1 if fenced else None
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute(
                "INSERT OR IGNORE INTO operations "
                "(tenant, operation, fingerprint, state, result, claimant_epoch) "
                "VALUES (?, ?, ?, 'pending', NULL, ?)",
                (tenant, operation, fingerprint, epoch))
            if cursor.rowcount == 1:
                return "claimed", None, epoch
            row = db.execute(
                "SELECT fingerprint, state, result, claimant_epoch FROM operations "
                "WHERE tenant=? AND operation=?", (tenant, operation)).fetchone()
            if row[0] != fingerprint or (row[3] is not None) != fenced:
                raise OperationConflict("operation identity conflict")
            # A repeated claim must not confer ownership or a new epoch.
            return row[1], json.loads(row[2]) if row[2] is not None else None, None

    def claim(self, tenant, operation, request):
        """Trusted compatibility API; cannot claim or replay fenced records."""
        state, result, _ = self._claim(tenant, operation, request, fenced=False)
        return state, result

    def claim_fenced(self, tenant, operation, request):
        """Return (state, result, epoch); only a new claim obtains an epoch."""
        return self._claim(tenant, operation, request, fenced=True)

    def complete(self, tenant, operation, result):
        """Trusted legacy completion; never completes a fenced record."""
        _validate_identity(tenant, operation)
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute(
                "UPDATE operations SET state='completed', result=? "
                "WHERE tenant=? AND operation=? AND state='pending' AND claimant_epoch IS NULL",
                (json.dumps(result, allow_nan=False), tenant, operation))
            if cursor.rowcount != 1:
                raise OperationConflict("operation unavailable or already completed")

    def complete_matching(self, tenant, operation, request, result):
        """Trusted legacy identity-bound completion; never completes fenced rows."""
        _validate_identity(tenant, operation)
        fingerprint = _fingerprint(request)
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute(
                "UPDATE operations SET state='completed', result=? "
                "WHERE tenant=? AND operation=? AND fingerprint=? AND state='pending' "
                "AND claimant_epoch IS NULL",
                (json.dumps(result, allow_nan=False), tenant, operation, fingerprint))
            if cursor.rowcount != 1:
                raise OperationConflict("operation unavailable or identity conflict")

    def pending_epoch(self, tenant, operation, request):
        """Trusted reconciliation inspection; not a model-facing ownership API."""
        _validate_identity(tenant, operation)
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute(
                "SELECT claimant_epoch FROM operations WHERE tenant=? AND operation=? "
                "AND fingerprint=? AND state='pending' AND claimant_epoch IS NOT NULL",
                (tenant, operation, _fingerprint(request))).fetchone()
            if row is None:
                raise OperationConflict("operation unavailable or identity conflict")
            return row[0]

    def transfer_fence(self, tenant, operation, request, expected_epoch):
        """Explicit reconciliation transfer, not a lease expiry or retry permission."""
        _validate_identity(tenant, operation)
        _validate_epoch(expected_epoch)
        if expected_epoch == (1 << 63) - 1:
            raise OperationConflict("claimant epoch exhausted")
        next_epoch = expected_epoch + 1
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute(
                "UPDATE operations SET claimant_epoch=? WHERE tenant=? AND operation=? "
                "AND fingerprint=? AND state='pending' AND claimant_epoch=?",
                (next_epoch, tenant, operation, _fingerprint(request), expected_epoch))
            if cursor.rowcount != 1:
                raise OperationConflict("operation unavailable or stale claimant")
        return next_epoch

    def complete_fenced(self, tenant, operation, request, epoch, result):
        """Match request, pending state and claimant epoch in one transaction."""
        _validate_identity(tenant, operation)
        _validate_epoch(epoch)
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute(
                "UPDATE operations SET state='completed', result=? "
                "WHERE tenant=? AND operation=? AND fingerprint=? AND state='pending' "
                "AND claimant_epoch=?",
                (json.dumps(result, allow_nan=False), tenant, operation, _fingerprint(request), epoch))
            if cursor.rowcount != 1:
                raise OperationConflict("operation unavailable or stale claimant")

    def reconcile_fenced(self, tenant, operation, request, expected_epoch, result):
        """Atomically fence the old claimant and record an independently confirmed result."""
        _validate_identity(tenant, operation)
        _validate_epoch(expected_epoch)
        if expected_epoch == (1 << 63) - 1:
            raise OperationConflict("claimant epoch exhausted")
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute(
                "UPDATE operations SET claimant_epoch=?, state='completed', result=? "
                "WHERE tenant=? AND operation=? AND fingerprint=? AND state='pending' "
                "AND claimant_epoch=?",
                (expected_epoch + 1, json.dumps(result, allow_nan=False), tenant, operation,
                 _fingerprint(request), expected_epoch))
            if cursor.rowcount != 1:
                raise OperationConflict("operation unavailable or stale claimant")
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
