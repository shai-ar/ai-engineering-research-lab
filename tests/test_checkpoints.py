import unittest,tempfile
from pathlib import Path
from ai_lab.checkpoints import Checkpoints
class CheckpointTests(unittest.TestCase):
    def test_resume(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"sessions.db"
            s=Checkpoints(p)
            s.create("a","x","initial")
            self.assertTrue(s.save("a","x",0,"next"))
            self.assertFalse(s.save("a","x",0,"stale"))
            s.close()
            s=Checkpoints(p)
            try:
                self.assertEqual(s.resume("a","x"),(1,"next"))
                with self.assertRaises(LookupError):
                    s.resume("b","x")
            finally:
                s.close()
