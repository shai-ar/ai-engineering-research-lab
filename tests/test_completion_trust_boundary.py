"""Characterization tests for the trusted-caller journal boundary.

These tests do not establish coordinator authorization or claimant fencing.
"""
import tempfile
import unittest
from pathlib import Path

from ai_lab.operation_journal import OperationJournal, OperationConflict
from ai_lab.authorized_replay import claim_authorized
from ai_lab.precall_authorization import Grant, ToolDenied


class CompletionTrustBoundaryTests(unittest.TestCase):
    def test_conflicting_session_cannot_claim_but_completion_trusts_caller(self):
        with tempfile.TemporaryDirectory() as tmp:
            journal = OperationJournal(Path(tmp) / "journal.db")
            grant = Grant("tenant", "agent", frozenset({"read"}))

            def claim(session, current=grant):
                return claim_authorized(journal, current, "tenant", "agent",
                                        "read", session, "operation", {})

            self.assertEqual(claim("owner"), ("claimed", None))
            with self.assertRaises(OperationConflict):
                claim("other")
            self.assertEqual(claim("owner"), ("pending", None))
            # The low-level completion API has no session parameter.
            # Only a trusted coordinator may invoke it.
            journal.complete("tenant", "operation", {"confirmed": True})
            with self.assertRaises(ToolDenied):
                claim("owner", Grant("tenant", "agent", frozenset()))
            self.assertEqual(claim("owner"), ("completed", {"confirmed": True}))
            with self.assertRaises(OperationConflict):
                claim("other")
