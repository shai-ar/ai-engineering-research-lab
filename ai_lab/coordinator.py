"""Offline release assessment: deterministic coordinator and specialist adapters."""
from dataclasses import dataclass, asdict
import json
import asyncio
import logging
from threading import BoundedSemaphore

from ai_lab.precall_authorization import authorize, invoke
from ai_lab.output_normalization import normalize_output


_CLEANUP_GRACE_SECONDS = 0.1
# Process-local admission covers running handlers and unfinished cleanup.
_lookup_slots = BoundedSemaphore(32)
_pending_cleanup = set()
_logger = logging.getLogger(__name__)


class LookupBusy(RuntimeError):
    """The process-local asynchronous lookup capacity is exhausted."""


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
    """Await one authorized lookup; reject overload and never retry."""
    # Denied callers must not observe saturation or reach the registry.
    authorize(grant, tenant, agent, tool)
    slots = _lookup_slots
    if not slots.acquire(blocking=False):
        raise LookupBusy("lookup capacity exhausted")

    async def execute():
        return await invoke(grant, tenant, agent, tool, registry, arguments)

    # Keep cancellation of the acceptance task independent of handler state.
    coroutine = execute()
    try:
        child = asyncio.create_task(coroutine)
    except BaseException:
        coroutine.close()
        slots.release()
        raise
    # Release only when the handler task is terminal, not when its caller exits.
    child.add_done_callback(lambda _: slots.release())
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
