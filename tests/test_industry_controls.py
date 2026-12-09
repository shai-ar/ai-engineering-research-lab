import unittest
from ai_lab.industry_controls import Context, intercept, normalize_output, handoff, fork_snapshot, reserve_budget

class ControlsTests(unittest.TestCase):
    def test_intercept(self):
        self.assertEqual(intercept("read",{"read"}),"read")
        with self.assertRaises(PermissionError):
            intercept("write",{"read"})
    def test_normalize(self):
        self.assertEqual(normalize_output({"count":1,"source":"synthetic"})["count"],1)
        with self.assertRaises(ValueError):
            normalize_output({"count":True,"source":"synthetic"})
    def test_handoff(self):
        c=Context("a",frozenset({"read"}),0)
        self.assertEqual(handoff(c,"a",{"read"}).depth,1)
        with self.assertRaises(PermissionError):
            handoff(c,"b",{"read"})
        with self.assertRaises(PermissionError):
            handoff(c,"a",{"write"})
    def test_fork(self):
        s={"count":1,"private":"synthetic"}
        f=fork_snapshot(s,{"count"})
        f["count"]=2
        self.assertEqual(s["count"],1)
        self.assertNotIn("private",f)
    def test_budget(self):
        self.assertEqual(reserve_budget(3,2),1)
        with self.assertRaises(ValueError):
            reserve_budget(1,2)
