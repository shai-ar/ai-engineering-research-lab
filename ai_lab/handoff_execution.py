"""Single-event-loop execution reservations for trusted specialist handlers."""
import asyncio
from collections import deque
from dataclasses import dataclass
from .handoff_policy import authorize, HandoffDenied
from .output_normalization import normalize_output
from .precall_authorization import authorize as authorize_tool, ToolDenied


@dataclass(frozen=True)
class Outcome:
    status: str
    value: object = None


@dataclass(frozen=True)
class AuditEvent:
    status: str
    tenant: str | None = None
    operation: str | None = None
    trace: str | None = None
    operator: str | None = None


@dataclass
class _Active:
    child: object
    operation: str
    handler_task: asyncio.Task
    cancel_requested: bool = False


def _control_authorized(grant, tenant, operator, permission):
    try:
        authorize_tool(grant, tenant, operator, permission)
    except ToolDenied:
        raise HandoffDenied("control denied") from None


def _operation_valid(operation):
    # Trusted opaque correlation identity, bounded for retention.
    return (type(operation) is str and 0 < len(operation) <= 128
            and operation.isascii()
            and all(c.isalnum() or c in "._:-" for c in operation))


class HandoffExecutor:
    def __init__(self, policies, handlers, *, concurrency=2, budget=8, depth=2, result_normalizers=None, audit_capacity=256):
        if any(type(v) is not int or v < 1 for v in (concurrency, budget, depth)):
            raise ValueError("invalid limits")
        self.policies = dict(policies)
        self.handlers = dict(handlers)
        self.concurrency = concurrency
        self.remaining = budget
        self.depth = depth
        self.active = 0
        if type(audit_capacity) is not int or audit_capacity < 1:
            raise ValueError("invalid audit capacity")
        self._audit = deque(maxlen=audit_capacity)
        self._audit_dropped = 0
        self.result_normalizers = dict(result_normalizers or {})
        self._inflight = {}
        self._used = set()

    @property
    def audit(self):
        """Immutable snapshot of payload-free lifecycle statuses."""
        return tuple(event.status for event in self._audit)

    @property
    def audit_dropped(self):
        return self._audit_dropped

    def audit_for(self, tenant, *, grant, operator):
        """Tenant-filtered diagnostic events; global diagnostics remain trusted-only."""
        _control_authorized(grant, tenant, operator, "read_handoff_audit")
        return tuple(event for event in self._audit if event.tenant == tenant)

    def cancel(self, tenant, operation, *, grant, operator):
        """Trusted operator control on the executor's single event loop.

        Authorize before operation lookup. Repeated cancellation is idempotent;
        completed or unknown operations return False. No rollback is implied.
        """
        _control_authorized(grant, tenant, operator, "cancel_handoff")
        if not _operation_valid(operation):
            raise HandoffDenied("control denied")
        active = self._inflight.get((tenant, operation))
        if active is None:
            return False
        if not active.cancel_requested:
            active.cancel_requested = True
            self._record("cancel_requested", active, operator=operator)
            active.handler_task.cancel()
        return True

    def _record(self, status, active=None, *, operator=None):
        if len(self._audit) == self._audit.maxlen:
            self._audit_dropped += 1
        self._audit.append(AuditEvent(status, active.child.tenant, active.operation,
                                      active.child.trace, operator) if active else AuditEvent(status))

    async def dispatch(self, parent, request, payload, *, timeout=1.0, operation=None):
        """An optional operation ID originates from trusted coordinator context.

        An admitted explicit ID cannot be reused within this executor lifetime.
        IDs are tenant-scoped; the used-ID set is bounded by the attempt budget.
        """
        if not 0 < timeout < float("inf"):
            raise ValueError("invalid timeout")
        try:
            child = authorize(parent, request,
                              self.policies.get(request.destination, frozenset()),
                              self.depth)
        except HandoffDenied:
            self._record("denied")
            raise
        if self.active >= self.concurrency or self.remaining <= 0:
            self._record("denied")
            raise HandoffDenied("execution limit exhausted")
        handler = self.handlers.get(request.destination)
        if handler is None:
            self._record("denied")
            raise HandoffDenied("destination unavailable")
        key = None
        if operation is not None:
            if not _operation_valid(operation):
                self._record("denied")
                raise HandoffDenied("invalid operation identity")
            key = (child.tenant, operation)
            if key in self._used:
                self._record("denied")
                raise HandoffDenied("operation already admitted")
        self.remaining -= 1
        self.active += 1
        active = None
        status = "failed"
        try:
            # Cooperative handlers must propagate cancellation.
            async def invoke():
                deadline = asyncio.get_running_loop().time() + timeout
                result = await handler(child, payload)
                if asyncio.get_running_loop().time() >= deadline:
                    raise asyncio.TimeoutError
                return result

            caller = asyncio.current_task()
            cancellation_baseline = caller.cancelling()
            handler_task = asyncio.create_task(invoke())
            if key is not None:
                active = _Active(child, operation, handler_task)
                self._used.add(key)
                self._inflight[key] = active
            self._record("admitted", active)
            result = await asyncio.wait_for(handler_task, timeout)
            # A handler may suppress cancellation inside wait_for. Never accept
            # its result when the dispatch task received a new cancellation.
            if caller.cancelling() > cancellation_baseline:
                raise asyncio.CancelledError
            if active is not None and active.cancel_requested:
                status = "cancelled"
                return Outcome(status)
            normalizer = self.result_normalizers.get(request.destination, normalize_output)
            value = normalizer(result)
            status = "completed"
            return Outcome(status, value)
        except asyncio.TimeoutError:
            status = "cancelled" if active is not None and active.cancel_requested else "timeout"
            return Outcome(status)
        except asyncio.CancelledError:
            status = "cancelled"
            # Child-task cancellation is an operator outcome. Propagate a
            # concurrent caller cancellation; never swallow it as a result.
            if (active is not None and active.cancel_requested
                    and caller.cancelling() == cancellation_baseline):
                return Outcome(status)
            raise
        except Exception:
            if active is not None and active.cancel_requested:
                status = "cancelled"
            return Outcome(status)
        finally:
            self.active -= 1
            if key is not None:
                self._inflight.pop(key, None)
            self._record(status, active)
