import unittest
from ai_lab.coordinator import Evidence, assess

class CoordinatorTests(unittest.TestCase):
    def test_pass_requires_human(self):
        r = assess(Evidence(True, 0, True))
        self.assertEqual(r["recommendation"], "human_review")
        self.assertFalse(r["deployment_authorized"])

    def test_security_blocks(self):
        self.assertEqual(assess(Evidence(True, 1, True))["recommendation"], "blocked")

    def test_quality_and_operations_block(self):
        for e in (Evidence(False, 0, True), Evidence(True, 0, False)):
            self.assertEqual(assess(e)["recommendation"], "blocked")

    def test_missing_worker_blocks(self):
        self.assertEqual(assess(Evidence(True, 0, True), {})["recommendation"], "blocked")

    def test_worker_failure_blocks(self):
        def fail(e):
            raise RuntimeError("private detail")
        r = assess(Evidence(True, 0, True), {"quality": fail, "security": lambda e: True, "operations": lambda e: True})
        self.assertEqual(r["specialists"]["quality"], "error")
        self.assertEqual(r["recommendation"], "blocked")

    def test_invalid_evidence(self):
        with self.assertRaises(ValueError):
            assess(Evidence(True, -1, True))
        with self.assertRaises(ValueError):
            assess(Evidence(True, False, True))
