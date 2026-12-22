import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from ai_lab.durable_lookup import (
    lookup, lookup_from_context, AuthenticatedLookupContext, TrustedLookupAdapter,
)
from ai_lab.operation_journal import OperationJournal
from ai_lab.precall_authorization import Grant, ToolDenied
from ai_lab.output_normalization import InvalidOutput


class DurableLookupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "journal.db"
        self.journal = OperationJournal(self.path)
        self.grant = Grant("tenant", "agent", frozenset({"read"}))
        self.handler = Mock(return_value='{"status":"ok","count":1,"email":"synthetic"}')

    def call(self, journal=None, identity="session", grant=None, arguments=None, registry=None):
        return lookup(journal if journal is not None else self.journal,
            grant if grant is not None else self.grant, "tenant", "agent",
            "read", "session", "operation",
            registry if registry is not None else {"read": self.handler},
            arguments if arguments is not None else {}, authenticated_session=identity)

    def test_denial_before_registry_or_journal_even_after_completion(self):
        for completed in (False, True):
            spy, registry = Mock(), Mock()
            with self.assertRaises(ToolDenied):
                self.call(spy, identity="other", registry=registry)
            with self.assertRaises(ToolDenied):
                self.call(spy, grant=Grant("tenant", "agent", frozenset()), registry=registry)
            self.assertEqual(spy.mock_calls, [])
            self.assertEqual(registry.mock_calls, [])
            self.assertEqual(self.handler.call_count, int(completed))
            if not completed:
                self.call()

    def test_replay_after_restart_is_redacted_and_not_dispatched(self):
        expected = ("completed", {"status": "ok", "count": 1})
        self.assertEqual(self.call(), expected)
        self.assertEqual(self.call(OperationJournal(self.path)), expected)
        self.handler.assert_called_once_with()

    def test_timeout_remains_pending_without_retry(self):
        self.handler.side_effect = TimeoutError("synthetic")
        with self.assertRaises(TimeoutError):
            self.call()
        self.assertEqual(self.call(OperationJournal(self.path)), ("pending", None))
        self.handler.assert_called_once_with()

    def test_invalid_result_remains_pending_without_retry(self):
        self.handler.return_value = '{"status":"ok","count":true}'
        with self.assertRaises(InvalidOutput):
            self.call()
        self.assertEqual(self.call(), ("pending", None))
        self.handler.assert_called_once_with()

    def test_malformed_arguments_do_not_claim(self):
        spy = Mock()
        with self.assertRaises(ValueError):
            self.call(spy, arguments={"unexpected": 1})
        self.assertEqual(spy.mock_calls, [])
        self.handler.assert_not_called()

    def test_context_resolver_mismatch_denies_before_journal_and_dispatch(self):
        spy, registry = Mock(), Mock()
        resolver = Mock(return_value="different-session")
        with self.assertRaises(ToolDenied):
            lookup_from_context(spy, self.grant, "tenant", "agent", "read",
                "session", "operation", registry, {}, {"authenticated": True},
                session_identity_resolver=resolver)
        resolver.assert_called_once_with({"authenticated": True})
        self.assertEqual(spy.mock_calls, [])
        self.assertEqual(registry.mock_calls, [])
        self.handler.assert_not_called()

    def test_context_resolver_identity_allows_normal_claim_and_completion(self):
        resolver = Mock(return_value="session")
        result = lookup_from_context(self.journal, self.grant, "tenant", "agent",
            "read", "session", "operation", {"read": self.handler}, {},
            {"authenticated": True}, session_identity_resolver=resolver)
        self.assertEqual(result, ("completed", {"status": "ok", "count": 1}))
        resolver.assert_called_once_with({"authenticated": True})
        self.handler.assert_called_once_with()

    def test_invalid_context_resolver_denies_before_journal(self):
        spy = Mock()
        with self.assertRaises(ToolDenied):
            lookup_from_context(spy, self.grant, "tenant", "agent", "read",
                "session", "operation", {}, {}, object(),
                session_identity_resolver=None)
        self.assertEqual(spy.mock_calls, [])


    def test_host_adapter_sources_all_identity_from_one_context(self):
        identity = AuthenticatedLookupContext(
            self.grant, "tenant", "agent", "read", "session"
        )
        resolver = Mock(return_value=identity)
        adapter = TrustedLookupAdapter(resolver)
        result = adapter.lookup(
            self.journal, "operation", {"read": self.handler}, {},
            {"host_authenticated": True},
        )
        self.assertEqual(result, ("completed", {"status": "ok", "count": 1}))
        resolver.assert_called_once_with({"host_authenticated": True})
        self.handler.assert_called_once_with()

    def test_host_adapter_rejects_malformed_context_before_side_effects(self):
        resolver = Mock(return_value={"tenant": "tenant", "session": "session"})
        adapter = TrustedLookupAdapter(resolver)
        journal, registry = Mock(), Mock()
        with self.assertRaises(ToolDenied):
            adapter.lookup(journal, "operation", registry, {}, object())
        self.assertEqual(journal.mock_calls, [])
        self.assertEqual(registry.mock_calls, [])
        self.handler.assert_not_called()

    def test_host_adapter_rejects_mismatched_grant_before_side_effects(self):
        identity = AuthenticatedLookupContext(
            Grant("other-tenant", "agent", frozenset({"read"})),
            "tenant", "agent", "read", "session",
        )
        adapter = TrustedLookupAdapter(Mock(return_value=identity))
        journal, registry = Mock(), Mock()
        with self.assertRaises(ToolDenied):
            adapter.lookup(journal, "operation", registry, {}, object())
        self.assertEqual(journal.mock_calls, [])
        self.assertEqual(registry.mock_calls, [])
        self.handler.assert_not_called()


    def test_host_adapter_rejects_tenant_agent_and_tool_mismatches_before_side_effects(self):
        identities = (
            AuthenticatedLookupContext(
                self.grant, "other-tenant", "agent", "read", "session"
            ),
            AuthenticatedLookupContext(
                self.grant, "tenant", "other-agent", "read", "session"
            ),
            AuthenticatedLookupContext(
                self.grant, "tenant", "agent", "write", "session"
            ),
        )
        for identity in identities:
            with self.subTest(identity=identity):
                resolver = Mock(return_value=identity)
                adapter = TrustedLookupAdapter(resolver)
                journal, registry = Mock(), Mock()
                with self.assertRaises(ToolDenied):
                    adapter.lookup(journal, "operation", registry, {}, object())
                resolver.assert_called_once()
                self.assertEqual(journal.mock_calls, [])
                self.assertEqual(registry.mock_calls, [])
                self.handler.assert_not_called()
