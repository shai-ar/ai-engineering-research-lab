"""Offline release assessment: deterministic coordinator and specialist adapters."""
from dataclasses import dataclass, asdict
import json
import asyncio
import logging

from ai_lab.precall_authorization import invoke
from ai_lab.output_normalization import normalize_output


_CLEANUP_GRACE_SECONDS = 0.1
_pending_cleanup = set()
_logger = logging.getLogger(__name__)


def _observe_cleanup(task):
    _pending_cleanup.discard(task)
    if not task.cancelled() and task.exception() is not None:
        _logger.warning("lookup cleanup failed")


def invoke_lookup(grant, tenant, agent, tool, registry, arguments):
    """Invoke an authorized synthetic lookup once and return validated output.

    Identity and registry must come from trusted application context.
    Handler failures propagate; this boundary does not retry or authorize deployment.
    """
    return normalize_output(invoke(grant, tenant, agent, tool, registry, arguments))

async def invoke_lookup_async(grant, tenant, agent, tool, registry, arguments):
    """Await one authorized lookup; propagate cancellation and timeout without retry."""
    async def execute():
        return await invoke(grant, tenant, agent, tool, registry, arguments)

    # Keep cancellation of the acceptance task independent of handler state.
    child = asyncio.create_task(execute())
    try:
        await asyncio.wait({child})
    except asyncio.CancelledError:
        child.cancel()
        _pending_cleanup.add(child)
        child.add_done_callback(_observe_cleanup)
        await asyncio.wait({child}, timeout=_CLEANUP_GRACE_SECONDS)
        raise
    return normalize_output(child.result())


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
