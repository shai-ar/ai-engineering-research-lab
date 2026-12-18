import asyncio
import unittest
from unittest.mock import Mock, patch
from ai_lab.coordinator import invoke_lookup_async
from ai_lab.precall_authorization import Grant, ToolDenied


class AsyncLookupTests(unittest.IsolatedAsyncioTestCase):
    async def test_cancel_running_handler(self):
        started, cleaned = asyncio.Event(), asyncio.Event()
        calls = []

        async def handler():
            calls.append(1)
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                cleaned.set()

        grant = Grant("tenant-a", "reader", frozenset({"read"}))
        with patch("ai_lab.coordinator.normalize_output") as normalize:
            task = asyncio.create_task(invoke_lookup_async(
                grant, "tenant-a", "reader", "read", {"read": handler}, {}))
            try:
                await asyncio.wait_for(started.wait(), 2)
            finally:
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task
            self.assertTrue(cleaned.is_set())
            self.assertEqual(calls, [1])
            normalize.assert_not_called()

    async def test_denial_precedes_registry_access(self):
        registry = Mock()
        grant = Grant("tenant-a", "reader", frozenset({"read"}))
        with self.assertRaises(ToolDenied):
            await invoke_lookup_async(grant, "tenant-b", "reader", "read", registry, {})
        self.assertEqual(registry.mock_calls, [])

    async def test_success_redacts(self):
        async def handler():
            return '{"status":"ok","count":1,"email":"example.invalid"}'
        grant = Grant("tenant-a", "reader", frozenset({"read"}))
        self.assertEqual(await invoke_lookup_async(
            grant, "tenant-a", "reader", "read", {"read": handler}, {}),
            {"status": "ok", "count": 1})

    async def test_cancel_suppressed_by_handler_rejects_late_result(self):
        started = asyncio.Event()
        calls = []

        async def handler():
            calls.append(1)
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                return '{"status":"ok","count":1}'

        grant = Grant("tenant-a", "reader", frozenset({"read"}))
        with patch("ai_lab.coordinator.normalize_output") as normalize:
            task = asyncio.create_task(invoke_lookup_async(
                grant, "tenant-a", "reader", "read", {"read": handler}, {}))
            try:
                await asyncio.wait_for(started.wait(), 2)
            finally:
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task
            self.assertEqual(calls, [1])
            normalize.assert_not_called()

    async def test_cancel_cleared_by_handler_rejects_late_result(self):
        started = asyncio.Event()
        calls = []

        async def handler():
            calls.append(1)
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                asyncio.current_task().uncancel()
                return '{"status":"ok","count":1}'

        grant = Grant("tenant-a", "reader", frozenset({"read"}))
        with patch("ai_lab.coordinator.normalize_output") as normalize:
            task = asyncio.create_task(invoke_lookup_async(
                grant, "tenant-a", "reader", "read", {"read": handler}, {}))
            try:
                await asyncio.wait_for(started.wait(), 2)
            finally:
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task
            self.assertEqual(calls, [1])
            normalize.assert_not_called()
