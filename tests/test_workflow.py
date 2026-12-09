import unittest,tempfile
from pathlib import Path
from ai_lab.contracts import Request
from ai_lab.workflow import Workflow
class WorkflowTests(unittest.TestCase):
    def test_replay_and_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"jobs.db"
            r=Request("a","telecom","duplicates",("billing",))
            args=(r,"job",{"a":{"billing"}},{"usage.read"})
            w=Workflow(p)
            result=w.run(*args,[{"tenant":"a","id":"1"},{"tenant":"a","id":"1"},{"tenant":"b","id":"2"}])
            self.assertEqual(result["duplicates"],["1"])
            self.assertEqual(result["unique_events"],1)
            w.close()
            w=Workflow(p)
            self.assertEqual(w.run(*args,[]),result)
            with self.assertRaises(PermissionError): w.run(r,"job",{"a":{"billing"}},set(),[])
            with self.assertRaises(ValueError): w.run(Request("a","telecom","different",("billing",)),"job",{"a":{"billing"}},{"usage.read"},[])
            w.close()
