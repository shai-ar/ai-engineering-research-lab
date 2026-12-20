"""Cross-tenant durable replay and completion isolation regressions."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from ai_lab.authorized_replay import claim_authenticated, complete_authorized
from ai_lab.operation_journal import OperationJournal, OperationConflict
from ai_lab.precall_authorization import Grant, ToolDenied


class TenantRecoveryTests(unittest.TestCase):
    def test_same_operation_and_session_are_isolated_across_tenants(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal.db"
            journal = OperationJournal(path)
            a = Grant("a", "agent", frozenset({"read"}))
            b = Grant("b", "agent", frozenset({"read"}))

            def claim(j, grant, tenant):
                return claim_authenticated(j, grant, tenant, "agent", "read",
                    "session", "operation", {}, authenticated_session="session")

            def complete(j, grant, tenant, result):
                complete_authorized(j, grant, tenant, "agent", "read",
                    "session", "operation", {}, result,
                    authenticated_session="session")

            self.assertEqual(claim(journal, a, "a"), ("claimed", None))
            self.assertEqual(claim(journal, b, "b"), ("claimed", None))
            complete(journal, a, "a", {"count": 1})
            reopened = OperationJournal(path)
            spy = Mock(wraps=reopened)
            with self.assertRaises(ToolDenied):
                claim(spy, b, "a")
            with self.assertRaises(ToolDenied):
                complete(spy, b, "a", {"count": 99})
            self.assertEqual(spy.mock_calls, [])
            self.assertEqual(claim(reopened, a, "a"), ("completed", {"count": 1}))
            self.assertEqual(claim(reopened, b, "b"), ("pending", None))
            complete(reopened, b, "b", {"count": 2})
            self.assertEqual(claim(reopened, b, "b"), ("completed", {"count": 2}))
            self.assertEqual(claim(reopened, a, "a"), ("completed", {"count": 1}))

    def test_invalid_result_does_not_consume_pending_operation(self):
        with tempfile.TemporaryDirectory() as tmp:
            journal = OperationJournal(Path(tmp) / "journal.db")
            grant = Grant("a", "agent", frozenset({"read"}))
            args = (journal, grant, "a", "agent", "read", "session", "op", {})
            context = {"authenticated_session": "session"}
            self.assertEqual(claim_authenticated(*args, **context), ("claimed", None))
            with self.assertRaises(ValueError):
                complete_authorized(*args, {"count": float("nan")}, **context)
            self.assertEqual(claim_authenticated(*args, **context), ("pending", None))
            complete_authorized(*args, {"count": 1}, **context)
            with self.assertRaises(OperationConflict):
                complete_authorized(*args, {"count": 2}, **context)
            self.assertEqual(claim_authenticated(*args, **context),
                             ("completed", {"count": 1}))
