"""Deterministic ownership, migration and human recovery boundary regressions."""
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier, Event
from unittest.mock import Mock

from ai_lab.authorized_replay import (
    claim_fenced_authenticated, complete_fenced_authorized, reconcile_fenced_authorized,
)
from ai_lab.durable_lookup import lookup, reconcile_lookup
from ai_lab.operation_journal import OperationJournal, OperationConflict
from ai_lab.output_normalization import InvalidOutput
from ai_lab.precall_authorization import Grant, ToolDenied


class ClaimantFencingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "journal.db"
        self.journal = OperationJournal(self.path)
        self.grant = Grant("tenant", "agent", frozenset({"read"}))
        self.recovery = Grant("tenant", "operator", frozenset({"reconcile_lookup"}))
        self.request = {"agent": "agent", "tool": "read", "session": "session", "arguments": {}}
        self.args = ("tenant", "op", self.request)

    def test_only_new_claim_owns_epoch_and_legacy_paths_cannot_bypass(self):
        self.assertEqual(self.journal.claim_fenced(*self.args), ("claimed", None, 1))
        self.assertEqual(OperationJournal(self.path).claim_fenced(*self.args),
                         ("pending", None, None))
        for call in (
            lambda: self.journal.claim(*self.args),
            lambda: self.journal.complete("tenant", "op", {}),
            lambda: self.journal.complete_matching(*self.args, {}),
            lambda: self.journal.complete_fenced(*self.args, True, {}),
            lambda: self.journal.complete_fenced(*self.args, 0, {}),
            lambda: self.journal.complete_fenced(*self.args, 1 << 63, {}),
        ):
            with self.assertRaises(OperationConflict):
                call()
        self.assertEqual(self.journal.pending_epoch(*self.args), 1)
        self.journal.complete_fenced(*self.args, 1, {"count": 1})
        self.assertEqual(self.journal.claim_fenced(*self.args), ("completed", {"count": 1}, None))
        with self.assertRaises(OperationConflict):
            self.journal.claim(*self.args)

    def test_reassignment_race_has_one_winner_and_rejects_stale_completion(self):
        self.journal.claim_fenced(*self.args)
        gate = Barrier(2, timeout=5)

        def transfer():
            j = OperationJournal(self.path)
            gate.wait()
            try:
                return j.transfer_fence(*self.args, 1)
            except OperationConflict:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _: transfer(), range(2)))
        self.assertCountEqual(outcomes, [2, None])
        j = OperationJournal(self.path)
        with self.assertRaises(OperationConflict):
            j.complete_fenced(*self.args, 1, {"count": 99})
        with self.assertRaises(OperationConflict):
            j.complete_fenced("other", "op", self.request, 2, {})
        with self.assertRaises(OperationConflict):
            j.complete_fenced("tenant", "op", {"different": 1}, 2, {})
        self.assertEqual(j.pending_epoch(*self.args), 2)
        j.complete_fenced(*self.args, 2, {"count": 1})
        with self.assertRaises(OperationConflict):
            j.transfer_fence(*self.args, 2)
        self.assertEqual(j.claim_fenced(*self.args), ("completed", {"count": 1}, None))

    def test_concurrent_new_claim_dispatches_only_once(self):
        barrier = Barrier(2, timeout=5)
        entered, finish = Event(), Event()

        def handler():
            entered.set()
            if not finish.wait(5):
                raise TimeoutError("test synchronization deadline")
            return '{"status":"ok","count":1}'

        calls = Mock(side_effect=handler)

        def run():
            j = OperationJournal(self.path)
            barrier.wait()
            return self.call(j, calls)

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(run) for _ in range(2)]
            try:
                self.assertTrue(entered.wait(5))
                # One returns pending while the winner is blocked in dispatch.
                from concurrent.futures import wait, FIRST_COMPLETED
                done, _ = wait(futures, timeout=5, return_when=FIRST_COMPLETED)
                self.assertEqual(len(done), 1)
                self.assertEqual(next(iter(done)).result(), ("pending", None))
            finally:
                finish.set()
            self.assertCountEqual([f.result()[0] for f in futures], ["pending", "completed"])
        calls.assert_called_once_with()

    def test_migrate_old_schema_without_reclassifying_legacy_records(self):
        old = self.path.with_name("old.db")
        with closing(sqlite3.connect(old)) as db, db:
            db.execute("CREATE TABLE operations (tenant TEXT NOT NULL, operation TEXT NOT NULL, "
                       "fingerprint TEXT NOT NULL, state TEXT NOT NULL, result TEXT, "
                       "PRIMARY KEY (tenant, operation))")
            # Populate an actual v1 pending record with the existing fingerprint algorithm.
            import hashlib
            db.execute("INSERT INTO operations VALUES (?, ?, ?, 'pending', NULL)",
                       ("tenant", "legacy", hashlib.sha256(b"{}").hexdigest()))
        with ThreadPoolExecutor(max_workers=2) as pool:
            journals = list(pool.map(lambda _: OperationJournal(old), range(2)))
        j = journals[0]
        self.assertEqual(j.claim("tenant", "legacy", {}), ("pending", None))
        with self.assertRaises(OperationConflict):
            j.claim_fenced("tenant", "legacy", {})
        j.complete("tenant", "legacy", {"old": True})
        self.assertEqual(journals[1].claim("tenant", "legacy", {}), ("completed", {"old": True}))
        self.assertEqual(j.claim_fenced(*self.args), ("claimed", None, 1))

    def call(self, journal, handler):
        return lookup(journal, self.grant, "tenant", "agent", "read", "session", "op",
                      {"read": handler}, {}, authenticated_session="session")

    def recover(self, journal, raw, *, expected=1, grant=None, recovery=None, identity="session"):
        return reconcile_lookup(journal, grant if grant is not None else self.grant,
            "tenant", "agent", "read", "session", "op", {}, authenticated_session=identity,
            expected_epoch=expected, confirmed_raw=raw,
            recovery_grant=recovery if recovery is not None else self.recovery, operator="operator")

    def test_lost_response_then_authorized_operator_recovers_without_redispatch(self):
        effects = []
        raw = '{"status":"ok","count":1,"email":"synthetic"}'
        def effect():
            effects.append(raw)
            raise TimeoutError("response lost")
        handler = Mock(side_effect=effect)
        with self.assertRaises(TimeoutError):
            self.call(self.journal, handler)
        j = OperationJournal(self.path)
        self.assertEqual(self.call(j, handler), ("pending", None))
        spy = Mock(wraps=j)
        for kwargs in (
            {"identity": "other"},
            {"grant": Grant("tenant", "agent", frozenset())},
            {"recovery": Grant("tenant", "operator", frozenset())},
            {"recovery": Grant("other", "operator", frozenset({"reconcile_lookup"}))},
        ):
            with self.assertRaises(ToolDenied):
                self.recover(spy, raw, **kwargs)
        with self.assertRaises(InvalidOutput):
            self.recover(spy, '{"status":"ok","count":true}')
        self.assertEqual(spy.mock_calls, [])
        self.assertEqual(j.pending_epoch(*self.args), 1)
        # Trusted operator observes the fixture's recorded external result.
        self.assertEqual(effects, [raw])
        expected = ("completed", {"status": "ok", "count": 1})
        self.assertEqual(self.recover(j, effects[0]), expected)
        with self.assertRaises(OperationConflict):
            j.complete_fenced(*self.args, 1, {"count": 99})
        with self.assertRaises(OperationConflict):
            self.recover(j, raw)
        self.assertEqual(self.call(OperationJournal(self.path), handler), expected)
        handler.assert_called_once_with()
        with closing(sqlite3.connect(self.path)) as db:
            result, epoch = db.execute("SELECT result, claimant_epoch FROM operations").fetchone()
        self.assertNotIn("email", result)
        self.assertNotIn("synthetic", result)
        self.assertEqual(epoch, 2)

    def test_denial_precedes_fenced_adapter_journal_access(self):
        spy = Mock()
        args = (spy, self.grant, "tenant", "agent", "read", "session", "op", {})
        for f in (
            lambda: claim_fenced_authenticated(*args, authenticated_session="other"),
            lambda: complete_fenced_authorized(*args, {}, authenticated_session="other", epoch=1),
            lambda: reconcile_fenced_authorized(*args, {}, authenticated_session="session",
                expected_epoch=1, recovery_grant=self.grant, operator="operator"),
        ):
            with self.assertRaises(ToolDenied):
                f()
        self.assertEqual(spy.mock_calls, [])

    def test_failed_or_stale_reconciliation_does_not_change_pending_epoch(self):
        self.journal.claim_fenced(*self.args)
        with self.assertRaises(ValueError):
            self.journal.reconcile_fenced(*self.args, 1, {"value": float("nan")})
        with self.assertRaises(OperationConflict):
            self.journal.reconcile_fenced(*self.args, 2, {})
        self.assertEqual(self.journal.pending_epoch(*self.args), 1)
        self.assertEqual(self.journal.claim_fenced(*self.args), ("pending", None, None))
