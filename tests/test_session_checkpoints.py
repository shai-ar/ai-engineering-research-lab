import tempfile
import unittest
from pathlib import Path
from ai_lab.session_checkpoints import SessionStore, SessionConflict


class SessionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "sessions.db"
        self.store = SessionStore(self.path)
        self.sid = self.store.create("a", {"step": 0})

    def test_restart(self):
        self.assertEqual(self.store.checkpoint("a", self.sid, 0, {"step": 1}), 1)
        self.assertEqual(SessionStore(self.path).read("a", self.sid),
                         (1, {"step": 1}, None, None))

    def test_tenant_denial(self):
        for operation in (lambda: self.store.read("b", self.sid),
                          lambda: self.store.checkpoint("b", self.sid, 0, {}),
                          lambda: self.store.fork("b", self.sid, 0)):
            with self.assertRaises(SessionConflict):
                operation()

    def test_stale_write_and_fork(self):
        self.store.checkpoint("a", self.sid, 0, {"step": 1})
        with self.assertRaises(SessionConflict):
            self.store.checkpoint("a", self.sid, 0, {})
        with self.assertRaises(SessionConflict):
            self.store.fork("a", self.sid, 0)
        self.assertEqual(self.store.read("a", self.sid)[1], {"step": 1})

    def test_fork_isolation(self):
        child = self.store.fork("a", self.sid, 0)
        self.store.checkpoint("a", self.sid, 0, {"step": 1})
        self.assertEqual(self.store.read("a", child), (0, {"step": 0}, self.sid, 0))
        self.store.checkpoint("a", child, 0, {"step": 2})
        self.assertEqual(self.store.read("a", self.sid)[1], {"step": 1})
