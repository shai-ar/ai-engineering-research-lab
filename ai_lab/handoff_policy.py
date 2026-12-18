"""Offline handoff policy. Context and destination policies are trusted inputs."""
from dataclasses import dataclass


class HandoffDenied(ValueError):
    pass


@dataclass(frozen=True)
class Context:
    tenant: str
    capabilities: frozenset[str]
    ancestry: tuple[str, ...]
    trace: str


@dataclass(frozen=True)
class Request:
    tenant: str
    destination: str
    capabilities: frozenset[str]


def authorize(parent: Context, request: Request,
              destination_capabilities: frozenset[str], max_depth: int) -> Context:
    """Derive child authority; reject escalation rather than silently granting it."""
    if not parent.tenant or request.tenant != parent.tenant:
        raise HandoffDenied("tenant mismatch")
    if not request.destination or request.destination in parent.ancestry:
        raise HandoffDenied("invalid destination or cycle")
    if len(parent.ancestry) - 1 >= max_depth:
        raise HandoffDenied("depth exhausted")
    allowed = parent.capabilities & destination_capabilities
    if not request.capabilities or not request.capabilities <= allowed:
        raise HandoffDenied("capability denied")
    return Context(parent.tenant, request.capabilities,
                   parent.ancestry + (request.destination,), parent.trace)
