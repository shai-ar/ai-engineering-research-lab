import asyncio
import unittest
from ai_lab.handoff_policy import Context, Request, HandoffDenied
from ai_lab.handoff_execution import HandoffExecutor


class ExecutionTests(unittest.IsolatedAsyncioTestCase):
    async def test_denial_and_budget(self):
        calls = []
        async def handler(ctx, payload):
            calls.append(ctx.tenant)
            return payload
        executor = HandoffExecutor({"child": frozenset({"read"})},
                                   {"child": handler}, budget=1, result_normalizers={"child": int})
        parent = Context("a", frozenset({"read"}), ("root",), "trace")
        with self.assertRaises(HandoffDenied):
            await executor.dispatch(parent, Request("b", "child", frozenset({"read"})), {})
        self.assertEqual(calls, [])
        request = Request("a", "child", frozenset({"read"}))
        self.assertEqual((await executor.dispatch(parent, request, 7)).value, 7)
        with self.assertRaises(HandoffDenied):
            await executor.dispatch(parent, request, {})
        self.assertEqual(calls, ["a"])

    async def test_cancellation_and_concurrency(self):
        started = asyncio.Event()
        async def handler(ctx, payload):
            started.set()
            await asyncio.Event().wait()
        executor = HandoffExecutor({"child": frozenset({"read"})},
                                   {"child": handler}, concurrency=1)
        parent = Context("a", frozenset({"read"}), ("root",), "trace")
        request = Request("a", "child", frozenset({"read"}))
        task = asyncio.create_task(executor.dispatch(parent, request, None))
        await started.wait()
        with self.assertRaises(HandoffDenied):
            await executor.dispatch(parent, request, None)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(executor.active, 0)
        self.assertEqual((await executor.dispatch(parent, request, None, timeout=.01)).status, "timeout")
        self.assertEqual(executor.active, 0)

    async def test_failure_isolation(self):
        async def handler(ctx, payload):
            if payload:
                raise RuntimeError("sensitive details")
            return 42
        executor = HandoffExecutor({"child": frozenset({"read"})}, {"child": handler}, result_normalizers={"child": int})
        parent = Context("a", frozenset({"read"}), ("root",), "trace")
        request = Request("a", "child", frozenset({"read"}))
        failed, good = await asyncio.gather(executor.dispatch(parent, request, True),
                                              executor.dispatch(parent, request, False))
        self.assertEqual((failed.status, failed.value), ("failed", None))
        self.assertEqual(good.value, 42)

    async def test_default_result_boundary(self):
        async def handler(ctx, payload):
            return payload
        executor = HandoffExecutor({"child": frozenset({"read"})}, {"child": handler})
        parent = Context("a", frozenset({"read"}), ("root",), "trace")
        request = Request("a", "child", frozenset({"read"}))
        good = await executor.dispatch(parent, request, '{"status":"ok","count":1,"token":"synthetic","email":"example.invalid"}')
        self.assertEqual(good.value, {"status": "ok", "count": 1})
        for raw in ('not json', '{"status":"ok","count":true}', '{"status":"ok","count":1,"extra":"untrusted"}'):
            outcome = await executor.dispatch(parent, request, raw)
            self.assertEqual((outcome.status, outcome.value), ("failed", None))
            self.assertEqual(executor.active, 0)

    async def test_late_result_after_suppressed_timeout(self):
        normalized = []
        async def handler(ctx, payload):
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                return 42
        def normalize(value):
            normalized.append(value)
            return value
        executor = HandoffExecutor({"child": frozenset({"read"})},
                                   {"child": handler},
                                   result_normalizers={"child": normalize})
        parent = Context("a", frozenset({"read"}), ("root",), "trace")
        request = Request("a", "child", frozenset({"read"}))
        outcome = await executor.dispatch(parent, request, None, timeout=.01)
        self.assertEqual((outcome.status, outcome.value), ("timeout", None))
        self.assertEqual(normalized, [])
        self.assertEqual(executor.active, 0)

    async def test_payload_free_audit(self):
        async def handler(ctx, payload):
            if payload == "fail":
                raise RuntimeError("synthetic private detail")
            return payload
        executor = HandoffExecutor({"child": frozenset({"read"})}, {"child": handler},
                                   result_normalizers={"child": str})
        parent = Context("a", frozenset({"read"}), ("root",), "trace")
        request = Request("a", "child", frozenset({"read"}))
        with self.assertRaises(HandoffDenied):
            await executor.dispatch(parent, Request("b", "child", request.capabilities), "private")
        await executor.dispatch(parent, request, "private")
        await executor.dispatch(parent, request, "fail")
        self.assertEqual(executor.audit, ("denied", "admitted", "completed", "admitted", "failed"))
        self.assertEqual(executor.active, 0)

    async def test_bounded_audit_retention(self):
        async def handler(ctx, payload):
            return 1
        executor = HandoffExecutor({"child": frozenset({"read"})}, {"child": handler},
                                   audit_capacity=2, result_normalizers={"child": int})
        parent = Context("a", frozenset({"read"}), ("root",), "trace")
        request = Request("a", "child", frozenset({"read"}))
        for _ in range(3):
            with self.assertRaises(HandoffDenied):
                await executor.dispatch(parent, Request("b", "child", request.capabilities), None)
        self.assertEqual(executor.audit, ("denied", "denied"))
        self.assertEqual(executor.audit_dropped, 1)
        await executor.dispatch(parent, request, None)
        self.assertEqual(executor.audit, ("admitted", "completed"))
        self.assertEqual(executor.audit_dropped, 3)
        for capacity in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                HandoffExecutor({}, {}, audit_capacity=capacity)
