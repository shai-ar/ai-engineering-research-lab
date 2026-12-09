import json,tempfile
from pathlib import Path
from ai_lab.contracts import Request
from ai_lab.workflow import Workflow
def main():
    with tempfile.TemporaryDirectory() as d:
        w=Workflow(Path(d)/"demo.db")
        try:
            print(json.dumps(w.run(Request("demo","telecom","Investigate duplicates",("billing","security")),"demo-1",{"demo":{"billing","security"}},{"usage.read"},[{"tenant":"demo","id":"usage-1"},{"tenant":"demo","id":"usage-1"},{"tenant":"other","id":"private"}]),indent=2))
        finally: w.close()
if __name__=="__main__": main()
