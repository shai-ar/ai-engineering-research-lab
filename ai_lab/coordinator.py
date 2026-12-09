"""Offline release assessment: deterministic coordinator and specialist adapters."""
from dataclasses import dataclass, asdict
import json

@dataclass(frozen=True)
class Evidence:
    tests_passed: bool
    high_findings: int
    rollback_ready: bool

def assess(evidence, workers=None):
    if (type(evidence.tests_passed) is not bool or
        type(evidence.rollback_ready) is not bool or
        type(evidence.high_findings) is not int or evidence.high_findings < 0):
        raise ValueError("invalid evidence")
    if workers is None:
        workers = {
            "quality": lambda e: e.tests_passed,
            "security": lambda e: e.high_findings == 0,
            "operations": lambda e: e.rollback_ready,
        }
    results = {}
    for role in ("quality", "security", "operations"):
        try:
            result = workers[role](evidence)
            results[role] = "pass" if result is True else "block"
        except Exception:
            results[role] = "error"
    return {"specialists": results,
            "recommendation": "human_review" if all(v == "pass" for v in results.values()) else "blocked",
            "deployment_authorized": False}

if __name__ == "__main__":
    print(json.dumps(assess(Evidence(True, 0, True)), sort_keys=True))
