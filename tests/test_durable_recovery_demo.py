import json
import unittest

from ai_lab.durable_recovery_demo import run_scenario


class RecoveryDemoTests(unittest.TestCase):
    def test_synthetic_revenue_assurance_recovery(self):
        outcome = run_scenario()
        self.assertEqual(outcome["pending"], "pending")
        self.assertEqual(outcome["reconciled"], {"status": "ok", "count": 2})
        self.assertEqual(outcome["replay"], outcome["reconciled"])
        self.assertEqual(outcome["upstream_invocations"], 1)
        self.assertEqual(outcome["audit_events"], [
            "response_lost", "pending", "cross_tenant_denied",
            "operator_reconciled", "completed_replay",
        ])
        self.assertNotIn("email", json.dumps(outcome))
        self.assertNotIn("synthetic-only", json.dumps(outcome))
