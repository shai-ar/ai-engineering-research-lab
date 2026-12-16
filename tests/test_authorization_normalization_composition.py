"""Offline composition contract for issue #6; not a vendor SDK hook."""
import unittest
from unittest.mock import Mock, patch
from asyncio import CancelledError
from ai_lab.coordinator import invoke_lookup
from ai_lab.precall_authorization import Grant, ToolDenied
from ai_lab.output_normalization import InvalidOutput, normalize_output


class CompositionTests(unittest.TestCase):
    def setUp(self):
        self.grant = Grant("tenant-a", "reader", frozenset({"read"}))
        self.handler = Mock()
        self.normalize = Mock(wraps=normalize_output)
        patcher = patch('ai_lab.coordinator.normalize_output', self.normalize)
        patcher.start()
        self.addCleanup(patcher.stop)

    def call(self, tenant="tenant-a"):
        return invoke_lookup(self.grant, tenant, "reader", "read",
                             {"read": self.handler}, {})

    def test_denial_skips_handler_and_normalization(self):
        with self.assertRaisesRegex(ToolDenied, "^tool call denied$"):
            self.call("tenant-b")
        self.handler.assert_not_called()
        self.normalize.assert_not_called()

    def test_authorized_result_is_redacted(self):
        self.handler.return_value = '{"status":"ok","count":2,"token":"synthetic"}'
        self.assertEqual(self.call(), {"status": "ok", "count": 2})
        self.handler.assert_called_once_with()
        self.normalize.assert_called_once_with(self.handler.return_value)

    def test_malformed_result_fails_closed_without_retry(self):
        self.handler.return_value = '{"status":"ok","count":true}'
        with self.assertRaisesRegex(InvalidOutput, "^invalid tool output$"):
            self.call()
        self.handler.assert_called_once_with()
        self.normalize.assert_called_once()

    def test_timeout_skips_normalization_without_retry(self):
        self.handler.side_effect = TimeoutError("synthetic timeout")
        with self.assertRaises(TimeoutError):
            self.call()
        self.handler.assert_called_once_with()
        self.normalize.assert_not_called()

    def test_cancellation_skips_normalization_without_retry(self):
        self.handler.side_effect = CancelledError()
        with self.assertRaises(CancelledError):
            self.call()
        self.handler.assert_called_once_with()
        self.normalize.assert_not_called()
