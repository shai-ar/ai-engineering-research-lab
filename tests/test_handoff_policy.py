import unittest
from ai_lab.handoff_policy import Context, Request, authorize, HandoffDenied


class HandoffPolicyTests(unittest.TestCase):
    def setUp(self):
        self.parent = Context("a", frozenset({"read", "write"}), ("root",), "trace")
        self.allowed = frozenset({"read"})

    def test_child_scope(self):
        child = authorize(self.parent, Request("a", "child", self.allowed), self.allowed, 1)
        self.assertEqual(child, Context("a", self.allowed, ("root", "child"), "trace"))

    def test_denials(self):
        for request, depth in [
            (Request("b", "child", self.allowed), 1),
            (Request("a", "root", self.allowed), 1),
            (Request("a", "child", frozenset({"write"})), 1),
            (Request("a", "child", self.allowed), 0),
            (Request("a", "child", frozenset()), 1),
        ]:
            with self.subTest(request=request, depth=depth):
                with self.assertRaises(HandoffDenied):
                    authorize(self.parent, request, self.allowed, depth)

    def test_parent_cannot_delegate_unheld_capability(self):
        with self.assertRaises(HandoffDenied):
            authorize(self.parent, Request("a", "child", frozenset({"admin"})),
                      frozenset({"admin"}), 1)
