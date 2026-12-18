import asyncio
import unittest
from threading import BoundedSemaphore
from unittest.mock import Mock, patch
from ai_lab.coordinator import LookupBusy, invoke_lookup_async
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

    async def test_cleanup_deadline_rejects_late_failure(self):
        from ai_lab import coordinator
        started, release = asyncio.Event(), asyncio.Event()
        calls = []

        async def handler():
            calls.append(1)
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                await release.wait()
                raise RuntimeError("synthetic-sensitive-payload")

        grant = Grant("tenant-a", "reader", frozenset({"read"}))
        with patch.object(coordinator, "_CLEANUP_GRACE_SECONDS", 0), \
             patch.object(coordinator, "normalize_output") as normalize, \
             self.assertLogs(coordinator.__name__, level="WARNING") as logs:
            task = asyncio.create_task(invoke_lookup_async(
                grant, "tenant-a", "reader", "read", {"read": handler}, {}))
            try:
                await asyncio.wait_for(started.wait(), 2)
                task.cancel()
                done, _ = await asyncio.wait({task}, timeout=2)
                self.assertIn(task, done)
                with self.assertRaises(asyncio.CancelledError):
                    await task
                self.assertEqual(len(coordinator._pending_cleanup), 1)
            finally:
                release.set()
                await asyncio.gather(task, *tuple(coordinator._pending_cleanup),
                                     return_exceptions=True)
            self.assertEqual(calls, [1])
            self.assertFalse(coordinator._pending_cleanup)
            normalize.assert_not_called()
            self.assertEqual(logs.output, [
                "WARNING:ai_lab.coordinator:lookup cleanup failed"])


    async def test_repeated_cancel_preserves_cleanup_supervision(self):
        from ai_lab import coordinator
        started, cleaning, release = asyncio.Event(), asyncio.Event(), asyncio.Event()

        async def handler():
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                cleaning.set()
                await release.wait()
                return '{"status":"ok","count":1}'

        grant = Grant("tenant-a", "reader", frozenset({"read"}))
        with patch.object(coordinator, "_CLEANUP_GRACE_SECONDS", 60), \
             patch.object(coordinator, "normalize_output") as normalize:
            task = asyncio.create_task(invoke_lookup_async(
                grant, "tenant-a", "reader", "read", {"read": handler}, {}))
            try:
                await asyncio.wait_for(started.wait(), 2)
                task.cancel()
                await asyncio.wait_for(cleaning.wait(), 2)
                self.assertFalse(task.done())
                task.cancel()
                done, _ = await asyncio.wait({task}, timeout=2)
                self.assertIn(task, done)
                with self.assertRaises(asyncio.CancelledError):
                    await task
                self.assertEqual(len(coordinator._pending_cleanup), 1)
            finally:
                release.set()
                await asyncio.gather(task, *tuple(coordinator._pending_cleanup),
                                     return_exceptions=True)
            self.assertFalse(coordinator._pending_cleanup)
            normalize.assert_not_called()

    async def test_capacity_covers_active_and_pending_cleanup(self):
        from ai_lab import coordinator
        started, release = asyncio.Event(), asyncio.Event()
        calls = []

        async def handler():
            calls.append("slow")
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                await release.wait()
                return '{"status":"ok","count":1}'

        async def fast():
            calls.append("fast")
            return '{"status":"ok","count":2}'

        grant = Grant("tenant-a", "reader", frozenset({"read"}))
        registry = Mock()
        async def lookup(handler):
            return await invoke_lookup_async(
                grant, "tenant-a", "reader", "read", {"read": handler}, {})

        with patch.object(coordinator, "_lookup_slots", BoundedSemaphore(1)), \
             patch.object(coordinator, "_CLEANUP_GRACE_SECONDS", 0):
            task = asyncio.create_task(lookup(handler))
            try:
                await asyncio.wait_for(started.wait(), 2)
                with self.assertRaisesRegex(ToolDenied, "^tool call denied$"):
                    await invoke_lookup_async(
                        grant, "tenant-b", "reader", "read", registry, {})
                with self.assertRaisesRegex(LookupBusy, "^lookup capacity exhausted$"):
                    await invoke_lookup_async(
                        grant, "tenant-a", "reader", "read", registry, {})
                self.assertEqual(registry.mock_calls, [])
                with self.assertRaises(LookupBusy):
                    await lookup(fast)
                task.cancel()
                done, _ = await asyncio.wait({task}, timeout=2)
                self.assertIn(task, done)
                with self.assertRaises(asyncio.CancelledError):
                    await task
                self.assertEqual(len(coordinator._pending_cleanup), 1)
                with self.assertRaises(LookupBusy):
                    await lookup(fast)
                self.assertEqual(calls, ["slow"])
            finally:
                if not task.done():
                    task.cancel()
                release.set()
                await asyncio.gather(task, *tuple(coordinator._pending_cleanup),
                                     return_exceptions=True)
            self.assertFalse(coordinator._pending_cleanup)
            self.assertEqual(await lookup(fast), {"status": "ok", "count": 2})
            self.assertEqual(calls, ["slow", "fast"])

    async def test_capacity_released_after_handler_and_creation_failure(self):
        from ai_lab import coordinator

        async def failing():
            raise RuntimeError("handler failed")

        async def fast():
            return '{"status":"ok","count":1}'

        grant = Grant("tenant-a", "reader", frozenset({"read"}))
        async def lookup(handler):
            return await invoke_lookup_async(
                grant, "tenant-a", "reader", "read", {"read": handler}, {})

        with patch.object(coordinator, "_lookup_slots", BoundedSemaphore(1)):
            with patch.object(coordinator.asyncio, "create_task",
                              side_effect=RuntimeError("task creation failed")):
                with self.assertRaisesRegex(RuntimeError, "^task creation failed$"):
                    await lookup(fast)
            with self.assertRaisesRegex(RuntimeError, "^handler failed$"):
                await lookup(failing)
            self.assertEqual(await lookup(fast), {"status": "ok", "count": 1})
