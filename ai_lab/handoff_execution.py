"""Single-event-loop execution reservations for trusted specialist handlers."""
import asyncio
from dataclasses import dataclass
from .handoff_policy import authorize, HandoffDenied
from .output_normalization import normalize_output


@dataclass(frozen=True)
class Outcome:
    status: str
    value: object = None


class HandoffExecutor:
    def __init__(self, policies, handlers, *, concurrency=2, budget=8, depth=2, result_normalizers=None):
        if concurrency < 1 or budget < 1 or depth < 1:
            raise ValueError("invalid limits")
        self.policies = dict(policies)
        self.handlers = dict(handlers)
        self.concurrency = concurrency
        self.remaining = budget
        self.depth = depth
        self.active = 0
        self._audit = []
        self.result_normalizers = dict(result_normalizers or {})

    @property
    def audit(self):
        """Immutable snapshot of payload-free lifecycle statuses."""
        return tuple(self._audit)

    async def dispatch(self, parent, request, payload, *, timeout=1.0):
        if not 0 < timeout < float("inf"):
            raise ValueError("invalid timeout")
        try:
            child = authorize(parent, request,
                              self.policies.get(request.destination, frozenset()),
                              self.depth)
        except HandoffDenied:
            self._audit.append("denied")
            raise
        if self.active >= self.concurrency or self.remaining <= 0:
            self._audit.append("denied")
            raise HandoffDenied("execution limit exhausted")
        handler = self.handlers.get(request.destination)
        if handler is None:
            self._audit.append("denied")
            raise HandoffDenied("destination unavailable")
        self.remaining -= 1
        self.active += 1
        self._audit.append("admitted")
        status = "failed"
        try:
            # Cooperative handlers must propagate cancellation.
            async def invoke():
                deadline = asyncio.get_running_loop().time() + timeout
                result = await handler(child, payload)
                if asyncio.get_running_loop().time() >= deadline:
                    raise asyncio.TimeoutError
                return result

            result = await asyncio.wait_for(invoke(), timeout)
            normalizer = self.result_normalizers.get(request.destination, normalize_output)
            value = normalizer(result)
            status = "completed"
            return Outcome(status, value)
        except asyncio.TimeoutError:
            status = "timeout"
            return Outcome(status)
        except asyncio.CancelledError:
            status = "cancelled"
            raise
        except Exception:
            return Outcome("failed")
        finally:
            self.active -= 1
            self._audit.append(status)
