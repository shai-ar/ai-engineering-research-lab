"""Regression for authorization before registry or argument access (issue #6)."""
import unittest
from unittest.mock import Mock
from ai_lab.precall_authorization import Grant, ToolDenied, invoke


class RegistryBoundaryTests(unittest.TestCase):
    def test_denial_does_not_consult_registry(self):
        registry = Mock()
        grant = Grant("tenant-a", "reader", frozenset({"read"}))
        for tenant, agent, tool in (
            ("tenant-b", "reader", "read"),
            ("tenant-a", "other", "read"),
            ("tenant-a", "reader", "write"),
            ("tenant-a", "reader", "READ"),
        ):
            with self.subTest(tenant=tenant, agent=agent, tool=tool):
                with self.assertRaisesRegex(ToolDenied, "^tool call denied$"):
                    invoke(grant, tenant, agent, tool, registry, None)
        self.assertEqual(registry.mock_calls, [])

    def test_denial_does_not_expand_untrusted_arguments(self):
        class UntrustedArguments:
            def keys(self):
                raise AssertionError("arguments inspected before authorization")

        handler = Mock()
        grant = Grant("tenant-a", "reader", frozenset({"read"}))
        with self.assertRaisesRegex(ToolDenied, "^tool call denied$"):
            invoke(grant, "tenant-b", "reader", "read",
                   {"read": handler}, UntrustedArguments())
        handler.assert_not_called()

    def test_missing_registered_tool_is_denied(self):
        grant = Grant("tenant-a", "reader", frozenset({"read"}))
        with self.assertRaisesRegex(ToolDenied, "^tool call denied$"):
            invoke(grant, "tenant-a", "reader", "read", {}, None)

    def test_authorized_handler_failure_is_not_retried(self):
        handler = Mock(side_effect=TimeoutError("synthetic timeout"))
        grant = Grant("tenant-a", "reader", frozenset({"read"}))
        with self.assertRaises(TimeoutError):
            invoke(grant, "tenant-a", "reader", "read", {"read": handler}, {})
        handler.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
