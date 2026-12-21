"""Regression: rejected handoffs cannot consume execution reservations."""
import unittest
from ai_lab.handoff_policy import Context, Request, HandoffDenied
from ai_lab.handoff_execution import HandoffExecutor


class AdmissionBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def test_rejections_preserve_budget_and_skip_handler(self):
        calls = []
        async def handler(ctx, payload):
            calls.append(ctx.tenant)
            return 1
        executor = HandoffExecutor(
            {"child": frozenset({"read"}), "missing": frozenset({"read"})},
            {"child": handler}, budget=1, result_normalizers={"child": int})
        parent = Context("a", frozenset({"read", "write"}), ("root",), "trace")
        for request in (
            Request("b", "child", frozenset({"read"})),
            Request("a", "child", frozenset({"write"})),
            Request("a", "missing", frozenset({"read"})),
        ):
            with self.subTest(request=request):
                with self.assertRaises(HandoffDenied):
                    await executor.dispatch(parent, request, None)
                self.assertEqual(executor.remaining, 1)
                self.assertEqual(executor.active, 0)
                self.assertEqual(calls, [])
        outcome = await executor.dispatch(
            parent, Request("a", "child", frozenset({"read"})), None)
        self.assertEqual((outcome.status, outcome.value), ("completed", 1))
        self.assertEqual(executor.remaining, 0)
        self.assertEqual(executor.active, 0)
        self.assertEqual(calls, ["a"])
        self.assertEqual(executor.audit, ("denied", "denied", "denied", "admitted", "completed"))
