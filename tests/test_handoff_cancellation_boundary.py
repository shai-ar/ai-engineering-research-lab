"""Caller cancellation must not publish a suppressed handler result."""
import asyncio
import unittest
from ai_lab.handoff_policy import Context, Request
from ai_lab.handoff_execution import HandoffExecutor


class CancellationBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def test_caller_cancellation_discards_handler_result(self):
        started = asyncio.Event()
        suppressed = asyncio.Event()
        normalized = []

        async def handler(ctx, payload):
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                suppressed.set()
                return 42

        executor = HandoffExecutor(
            {"child": frozenset({"read"})}, {"child": handler},
            budget=1, result_normalizers={"child": normalized.append})
        parent = Context("a", frozenset({"read"}), ("root",), "trace")
        request = Request("a", "child", frozenset({"read"}))
        task = asyncio.create_task(executor.dispatch(parent, request, None))
        try:
            await asyncio.wait_for(started.wait(), 1)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            self.assertTrue(suppressed.is_set())
            self.assertEqual(normalized, [])
            self.assertEqual(executor.active, 0)
            self.assertEqual(executor.remaining, 0)
            self.assertEqual(executor.audit, ("admitted", "cancelled"))
        finally:
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
