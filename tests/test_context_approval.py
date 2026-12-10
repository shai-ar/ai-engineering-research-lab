import tempfile
import unittest
from pathlib import Path
from ai_lab.context_approval import ApprovalStore

class ApprovalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/"approval.db"
        self.s = ApprovalStore(self.path)
        self.a = "a"*64
        self.key = self.s.request("tenant-a", self.a, "sandbox", 100)
    def tearDown(self):
        self.s.close()
        self.tmp.cleanup()
    def enqueue(self, tenant="tenant-a", artifact=None, now=101):
        return self.s.enqueue(tenant, self.key, artifact or self.a, "sandbox", now)
    def test_review_and_replay(self):
        self.assertFalse(self.enqueue())
        self.assertTrue(self.s.approve("tenant-a", self.key, "reviewer", 101))
        self.assertTrue(self.enqueue())
        self.assertFalse(self.enqueue())
        self.assertEqual(self.s.db.execute("SELECT count(*) FROM release_queue").fetchone()[0], 1)
    def test_binding_and_expiry(self):
        self.assertFalse(self.s.approve("tenant-b", self.key, "reviewer", 101))
        self.assertTrue(self.s.approve("tenant-a", self.key, "reviewer", 101))
        self.assertFalse(self.enqueue(tenant="tenant-b"))
        self.assertFalse(self.enqueue(artifact="b"*64))
        self.assertFalse(self.enqueue(now=400))
    def test_restart(self):
        self.s.approve("tenant-a", self.key, "reviewer", 101)
        self.s.close()
        self.s = ApprovalStore(self.path)
        self.assertTrue(self.enqueue())
        self.assertFalse(self.enqueue())
    def test_atomic_rollback(self):
        self.s.approve("tenant-a", self.key, "reviewer", 101)
        self.s.db.execute("CREATE TRIGGER reject_queue BEFORE INSERT ON release_queue BEGIN SELECT RAISE(ABORT, 'injected'); END")
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            self.enqueue()
        self.s.db.execute("DROP TRIGGER reject_queue")
        self.assertTrue(self.enqueue())
    def test_invalid_request(self):
        with self.assertRaises(ValueError):
            self.s.request("tenant-a", self.a, "production", 100)

    def test_concurrent_consumption(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        self.assertTrue(self.s.approve("tenant-a", self.key, "reviewer", 101))
        barrier = Barrier(2)

        def attempt():
            store = ApprovalStore(self.path)
            try:
                barrier.wait(timeout=5)
                return store.enqueue("tenant-a", self.key, self.a, "sandbox", 102)
            finally:
                store.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: attempt(), range(2)))
        self.assertEqual(sorted(results), [False, True])
        self.assertEqual(self.s.db.execute(
            "SELECT count(*) FROM release_queue").fetchone()[0], 1)
