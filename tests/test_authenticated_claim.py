"""Authenticated claim/replay boundary; no vendor runtime required."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from ai_lab.authorized_replay import claim_authenticated, complete_authorized
from ai_lab.operation_journal import OperationJournal
from ai_lab.precall_authorization import Grant, ToolDenied


class AuthenticatedClaimTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "journal.db"
        self.journal = OperationJournal(self.path)
        self.grant = Grant("tenant", "agent", frozenset({"read"}))

    def claim(self, journal, authenticated="owner", session="owner", grant=None):
        return claim_authenticated(journal, grant if grant is not None else self.grant,
            "tenant", "agent", "read", session, "operation", {},
            authenticated_session=authenticated)

    def test_denial_before_claim_and_completed_replay(self):
        for state in ("absent", "pending", "completed"):
            with self.subTest(state=state):
                spy = Mock(wraps=self.journal)
                for identity in ("other", "", None, 1):
                    with self.assertRaises(ToolDenied):
                        self.claim(spy, authenticated=identity)
                with self.assertRaises(ToolDenied):
                    self.claim(spy, session="")
                with self.assertRaises(ToolDenied):
                    self.claim(spy, grant=Grant("tenant", "agent", frozenset()))
                self.assertEqual(spy.mock_calls, [])
            if state == "absent":
                self.assertEqual(self.claim(self.journal), ("claimed", None))
            elif state == "pending":
                complete_authorized(self.journal, self.grant, "tenant", "agent",
                    "read", "owner", "operation", {}, {"count": 1},
                    authenticated_session="owner")
        self.assertEqual(self.claim(OperationJournal(self.path)),
                         ("completed", {"count": 1}))

    def test_authenticated_context_must_be_plain_string(self):
        class Pretender:
            def __eq__(self, other):
                return True
        spy = Mock()
        with self.assertRaises(ToolDenied):
            self.claim(spy, authenticated=Pretender())
        with self.assertRaises(ToolDenied):
            complete_authorized(spy, self.grant, "tenant", "agent", "read",
                "owner", "operation", {}, {}, authenticated_session=Pretender())
        self.assertEqual(spy.mock_calls, [])
