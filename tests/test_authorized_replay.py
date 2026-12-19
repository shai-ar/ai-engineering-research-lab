"""Offline regression for current authorization before journal access."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from ai_lab.authorized_replay import claim_authorized
from ai_lab.operation_journal import OperationJournal, OperationConflict
from ai_lab.precall_authorization import Grant, ToolDenied


class AuthorizedReplayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "journal.db"
        self.journal = OperationJournal(self.path)
        self.grant = Grant("a", "reader", frozenset({"read"}))

    def claim(self, grant, journal=None, tenant="a", agent="reader",
              tool="read", session="s1", arguments=None):
        return claim_authorized(journal if journal is not None else self.journal,
                                grant, tenant, agent, tool, session, "op",
                                {} if arguments is None else arguments)

    def test_revocation_prevents_completed_replay(self):
        self.assertEqual(self.claim(self.grant), ("claimed", None))
        self.journal.complete("a", "op", {"count": 1})
        reopened = OperationJournal(self.path)
        spy = Mock(wraps=reopened)
        revoked = Grant("a", "reader", frozenset())
        with self.assertRaisesRegex(ToolDenied, "^tool call denied$"):
            self.claim(revoked, spy)
        self.assertEqual(spy.mock_calls, [])
        self.assertEqual(self.claim(self.grant, reopened),
                         ("completed", {"count": 1}))

    def test_denial_precedes_journal_and_argument_serialization(self):
        spy = Mock()
        for identity in ({"tenant": "b"}, {"agent": "other"}, {"tool": "write"}):
            with self.subTest(identity=identity):
                with self.assertRaisesRegex(ToolDenied, "^tool call denied$"):
                    self.claim(self.grant, spy, arguments=object(), **identity)
        self.assertEqual(spy.mock_calls, [])

    def test_authorized_identity_conflicts_and_tenant_isolation(self):
        self.assertEqual(self.claim(self.grant), ("claimed", None))
        self.journal.complete("a", "op", {"count": 1})
        with self.assertRaises(OperationConflict):
            self.claim(self.grant, session="s2")
        other = Grant("a", "other", frozenset({"read"}))
        with self.assertRaises(OperationConflict):
            self.claim(other, agent="other")
        other_tenant = Grant("b", "reader", frozenset({"read"}))
        self.assertEqual(self.claim(other_tenant, tenant="b"), ("claimed", None))
