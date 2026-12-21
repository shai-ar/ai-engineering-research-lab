import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from ai_lab.operation_journal import OperationJournal, OperationConflict


class JournalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "journal.db"
        self.journal = OperationJournal(self.path)

    def test_pending_survives_restart_without_reclaim(self):
        self.assertEqual(self.journal.claim("a", "op", {"step": 1}), ("claimed", None))
        self.assertEqual(OperationJournal(self.path).claim("a", "op", {"step": 1}), ("pending", None))

    def test_completed_replays_result(self):
        self.journal.claim("a", "op", {})
        self.journal.complete("a", "op", {"ok": True})
        self.assertEqual(OperationJournal(self.path).claim("a", "op", {}), ("completed", {"ok": True}))
        with self.assertRaises(OperationConflict):
            self.journal.complete("a", "op", {})

    def test_request_conflict_and_tenant_isolation(self):
        self.journal.claim("a", "op", {"step": 1})
        with self.assertRaises(OperationConflict):
            self.journal.claim("a", "op", {"step": 2})
        with self.assertRaises(OperationConflict):
            self.journal.complete("b", "op", {})
        self.assertEqual(self.journal.claim("b", "op", {}), ("claimed", None))

    def test_concurrent_claims(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            states = list(pool.map(lambda _: self.journal.claim("a", "op", {})[0], range(8)))
        self.assertEqual(states.count("claimed"), 1)
        self.assertEqual(states.count("pending"), 7)

    def test_invalid_result_preserves_pending(self):
        self.journal.claim("a", "op", {})
        with self.assertRaises(ValueError):
            self.journal.complete("a", "op", {"invalid": float("nan")})
        reopened = OperationJournal(self.path)
        self.assertEqual(reopened.claim("a", "op", {}), ("pending", None))
        reopened.complete("a", "op", {"reconciled": True})
        self.assertEqual(reopened.claim("a", "op", {}),
                         ("completed", {"reconciled": True}))

    def test_request_key_order_does_not_change_identity(self):
        self.assertEqual(self.journal.claim("a", "op", {"a": 1, "b": 2}),
                         ("claimed", None))
        self.assertEqual(self.journal.claim("a", "op", {"b": 2, "a": 1}),
                         ("pending", None))

    def test_lost_response_requires_reconciliation_before_replay(self):
        request = {"session": "s1", "tool": "reconcile", "amount": 42}
        effects = {}

        def dispatch():
            effects["op"] = effects.get("op", 0) + 1
            raise TimeoutError("response lost after effect")

        def attempt(journal):
            state, result = journal.claim("a", "op", request)
            if state == "claimed":
                dispatch()
            return state, result

        with self.assertRaises(TimeoutError):
            attempt(self.journal)
        reopened = OperationJournal(self.path)
        self.assertEqual(attempt(reopened), ("pending", None))
        self.assertEqual(effects["op"], 1)
        with self.assertRaises(OperationConflict):
            reopened.complete("b", "op", {"confirmed": True})
        # Trusted reconciliation observes the synthetic external effect.
        self.assertEqual(effects["op"], 1)
        reopened.complete("a", "op", {"confirmed": True})
        self.assertEqual(attempt(OperationJournal(self.path)),
                         ("completed", {"confirmed": True}))
        self.assertEqual(effects["op"], 1)
