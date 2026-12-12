import unittest
from unittest.mock import Mock
from ai_lab.precall_authorization import Grant, ToolDenied, invoke


class PrecallTests(unittest.TestCase):
    def setUp(self):
        self.grant = Grant("tenant-a", "reader", frozenset({"read"}))
        self.handler = Mock(return_value=7)
        self.registry = {"read": self.handler, "write": self.handler}

    def test_allowed(self):
        self.assertEqual(invoke(self.grant, "tenant-a", "reader", "read",
                                self.registry, {"item": 1}), 7)
        self.handler.assert_called_once_with(item=1)

    def test_denied_before_side_effect(self):
        for tenant, agent, tool in [
            ("tenant-b", "reader", "read"), ("tenant-a", "writer", "read"),
            ("tenant-a", "reader", "write"), ("tenant-a", "reader", ""),
            ("tenant-a", "reader", None), ("tenant-a", "reader", ["read"]),
        ]:
            with self.subTest(tenant=tenant, agent=agent, tool=tool):
                with self.assertRaisesRegex(ToolDenied, "^tool call denied$"):
                    invoke(self.grant, tenant, agent, tool, self.registry, {})
        self.handler.assert_not_called()

    def test_missing_handler(self):
        with self.assertRaises(ToolDenied):
            invoke(self.grant, "tenant-a", "reader", "read", {}, {})
        self.handler.assert_not_called()
