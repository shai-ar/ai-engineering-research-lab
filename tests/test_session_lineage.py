"""Offline regression for tenant-scoped session lineage."""
import sqlite3
import tempfile
from contextlib import closing
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

from ai_lab.session_lineage import SessionBusy, SessionConflict, SessionStore


class SessionLineageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = str(Path(self.tmp.name) / "sessions.db")
        self.store = SessionStore(self.path)
        self.sid = self.store.create("alpha", {"items": [1]})

    def test_restart(self):
        self.assertEqual(self.store.checkpoint("alpha", self.sid, 0, {"items": [2]}), 1)
        self.assertEqual(SessionStore(self.path).resume("alpha", self.sid),
                         (1, {"items": [2]}, None, None))

    def test_cross_tenant(self):
        for call in (lambda: self.store.resume("beta", self.sid),
                     lambda: self.store.checkpoint("beta", self.sid, 0, {}),
                     lambda: self.store.fork("beta", self.sid, 0)):
            with self.assertRaises(SessionConflict):
                call()
        self.assertEqual(self.store.resume("alpha", self.sid)[0:2], (0, {"items": [1]}))

    def test_fork_isolation(self):
        child = self.store.fork("alpha", self.sid, 0)
        self.store.checkpoint("alpha", self.sid, 0, {"items": [2]})
        self.assertEqual(self.store.resume("alpha", child),
                         (0, {"items": [1]}, self.sid, 0))
        self.store.checkpoint("alpha", child, 0, {"items": [3]})
        self.assertEqual(self.store.resume("alpha", self.sid)[1], {"items": [2]})

    def test_stale_and_invalid_versions(self):
        self.store.checkpoint("alpha", self.sid, 0, {})
        for version in (0, -1, True, "1", 2**63 - 1, 2**100):
            with self.subTest(version=version):
                with self.assertRaises(SessionConflict):
                    self.store.checkpoint("alpha", self.sid, version, {})
                with self.assertRaises(SessionConflict):
                    self.store.fork("alpha", self.sid, version)
        self.assertEqual(self.store.resume("alpha", self.sid)[0], 1)

    def test_malformed_state_does_not_mutate(self):
        for state in ([], {"bad": float("nan")}, {"bad": object()}, {"nested": [{1: "lossy"}]}, {"tuple": (1, 2)}):
            with self.assertRaises((ValueError, TypeError)):
                self.store.checkpoint("alpha", self.sid, 0, state)
        self.assertEqual(self.store.resume("alpha", self.sid)[0:2], (0, {"items": [1]}))

    def test_malformed_identifiers(self):
        for sid in ([], None, 123, "x", "z" * 32):
            with self.subTest(sid=sid):
                for call in (lambda: self.store.resume("alpha", sid),
                             lambda: self.store.checkpoint("alpha", sid, 0, {}),
                             lambda: self.store.fork("alpha", sid, 0)):
                    with self.assertRaises(SessionConflict):
                        call()
        self.assertEqual(self.store.resume("alpha", self.sid)[:2], (0, {"items": [1]}))

    def test_contention_retry_preserves_checkpoint(self):
        store = SessionStore(self.path, timeout=0)
        with closing(sqlite3.connect(self.path)) as lock:
            lock.execute("BEGIN IMMEDIATE")
            try:
                with self.assertRaises(SessionBusy):
                    store.checkpoint("alpha", self.sid, 0, {"items": [9]})
            finally:
                lock.rollback()
        self.assertEqual(store.resume("alpha", self.sid)[:2], (0, {"items": [1]}))
        self.assertEqual(store.checkpoint("alpha", self.sid, 0, {"items": [9]}), 1)
        with self.assertRaises(SessionConflict):
            store.checkpoint("alpha", self.sid, 0, {"items": [9]})

    def test_invalid_timeout(self):
        for timeout in (-1, 61, True, float("nan"), float("inf"), "0"):
            with self.assertRaises(ValueError):
                SessionStore(self.path, timeout=timeout)

    def test_concurrent_checkpoint_single_winner(self):
        barrier = Barrier(2)
        def attempt(value):
            barrier.wait(timeout=5)
            try:
                self.store.checkpoint("alpha", self.sid, 0, {"winner": value})
                return value
            except SessionConflict:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt, (1, 2)))
        winners = [v for v in results if v is not None]
        self.assertEqual(len(winners), 1)
        self.assertEqual(self.store.resume("alpha", self.sid)[0:2],
                         (1, {"winner": winners[0]}))


if __name__ == "__main__":
    unittest.main()
