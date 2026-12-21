"""Trusted tenant-scoped operator control and payload-free correlation."""
import asyncio
import unittest

from ai_lab.handoff_execution import HandoffExecutor
from ai_lab.handoff_policy import Context, Request, HandoffDenied
from ai_lab.precall_authorization import Grant


class OperatorControlTests(unittest.IsolatedAsyncioTestCase):
    def parent(self, tenant):
        return Context(tenant, frozenset({"read"}), ("root",), f"trace-{tenant}")

    def request(self, tenant):
        return Request(tenant, "child", frozenset({"read"}))

    def grant(self, tenant, *permissions):
        return Grant(tenant, "operator", frozenset(permissions))

    async def test_cancel_is_tenant_scoped_idempotent_and_rejects_uncancelled_result(self):
        started = {t: asyncio.Event() for t in ("a", "b")}
        release = asyncio.Event()
        cancelled = asyncio.Event()
        normalized = []

        async def handler(ctx, payload):
            started[ctx.tenant].set()
            try:
                await release.wait()
            except asyncio.CancelledError:
                cancelled.set()
                asyncio.current_task().uncancel()
                # Simulate cancellation suppression and delayed cleanup.
                await release.wait()
            return payload

        executor = HandoffExecutor({"child": frozenset({"read"})}, {"child": handler},
            budget=3, result_normalizers={"child": normalized.append})
        tasks = [asyncio.create_task(executor.dispatch(self.parent(t), self.request(t),
                   f"synthetic-payload-{t}", operation="same")) for t in ("a", "b")]
        try:
            await asyncio.wait_for(asyncio.gather(*(e.wait() for e in started.values())), 1)
            for unauthorized in (self.grant("b", "cancel_handoff"), self.grant("a")):
                with self.assertRaises(HandoffDenied):
                    executor.cancel("a", "same", grant=unauthorized, operator="operator")
            self.assertFalse(cancelled.is_set())
            allowed = self.grant("a", "cancel_handoff", "read_handoff_audit")
            self.assertTrue(executor.cancel("a", "same", grant=allowed, operator="operator"))
            await asyncio.wait_for(cancelled.wait(), 1)
            self.assertTrue(executor.cancel("a", "same", grant=allowed, operator="operator"))
            self.assertEqual(executor.active, 2)
            release.set()
            a, b = await asyncio.wait_for(asyncio.gather(*tasks), 1)
            self.assertEqual((a.status, a.value), ("cancelled", None))
            self.assertEqual(b.status, "completed")
            self.assertEqual(normalized, ["synthetic-payload-b"])
            self.assertFalse(executor.cancel("a", "same", grant=allowed, operator="operator"))
            events = executor.audit_for("a", grant=allowed, operator="operator")
            self.assertEqual([e.status for e in events], ["admitted", "cancel_requested", "cancelled"])
            self.assertEqual(events[1].operator, "operator")
            self.assertTrue(all((e.tenant, e.operation, e.trace) == ("a", "same", "trace-a") for e in events))
            self.assertNotIn("synthetic-payload", repr(events))
            self.assertEqual([e.status for e in executor.audit_for("b",
                grant=self.grant("b", "read_handoff_audit"), operator="operator")], ["admitted", "completed"])
            with self.assertRaises(HandoffDenied):
                executor.audit_for("b", grant=allowed, operator="operator")
            self.assertEqual(executor.active, 0)
            self.assertEqual(executor.remaining, 1)
        finally:
            release.set()
            await asyncio.gather(*tasks, return_exceptions=True)

    async def test_duplicate_and_malformed_operation_rejected_without_budget_use(self):
        calls = []
        async def handler(ctx, payload):
            calls.append(ctx.tenant)
            return 7
        executor = HandoffExecutor({"child": frozenset({"read"})}, {"child": handler},
            budget=3, result_normalizers={"child": int})
        for operation in ("", "a\n", "x"*129, True):
            with self.assertRaises(HandoffDenied):
                await executor.dispatch(self.parent("a"), self.request("a"), None, operation=operation)
        self.assertEqual(executor.remaining, 3)
        self.assertEqual(calls, [])
        await executor.dispatch(self.parent("a"), self.request("a"), None, operation="once")
        with self.assertRaises(HandoffDenied):
            await executor.dispatch(self.parent("a"), self.request("a"), None, operation="once")
        self.assertEqual(executor.remaining, 2)
        self.assertEqual(calls, ["a"])
        self.assertEqual((await executor.dispatch(self.parent("b"), self.request("b"),
                                                  None, operation="once")).status, "completed")

    async def test_operator_cancel_propagating_child_does_not_cancel_dispatch_caller(self):
        started = asyncio.Event()
        async def handler(ctx, payload):
            started.set()
            await asyncio.Event().wait()
        executor = HandoffExecutor({"child": frozenset({"read"})}, {"child": handler})
        task = asyncio.create_task(executor.dispatch(self.parent("a"), self.request("a"), None, operation="op"))
        try:
            await asyncio.wait_for(started.wait(), 1)
            self.assertTrue(executor.cancel("a", "op", grant=self.grant("a", "cancel_handoff"),
                                            operator="operator"))
            self.assertEqual((await asyncio.wait_for(task, 1)).status, "cancelled")
            self.assertEqual(executor.active, 0)
        finally:
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    async def test_tenant_audit_retention_is_bounded_and_permission_separated(self):
        async def handler(ctx, payload):
            return 1
        executor = HandoffExecutor({"child": frozenset({"read"})}, {"child": handler},
            result_normalizers={"child": int}, audit_capacity=2)
        for tenant in ("a", "b"):
            await executor.dispatch(self.parent(tenant), self.request(tenant), None, operation="op")
        self.assertEqual(executor.audit_dropped, 2)
        self.assertEqual(executor.audit_for("a", grant=self.grant("a", "read_handoff_audit"), operator="operator"), ())
        self.assertEqual([e.status for e in executor.audit_for("b",
            grant=self.grant("b", "read_handoff_audit"), operator="operator")], ["admitted", "completed"])
        with self.assertRaises(HandoffDenied):
            executor.audit_for("b", grant=self.grant("b", "cancel_handoff"), operator="operator")
        with self.assertRaises(HandoffDenied):
            executor.cancel("b", "op", grant=self.grant("b", "read_handoff_audit"), operator="operator")

    async def test_invalid_budget_configuration_rejected(self):
        for key in ("concurrency", "budget", "depth"):
            for value in (True, 1.5, 0, float("inf")):
                with self.assertRaises(ValueError):
                    HandoffExecutor({}, {}, **{key: value})
