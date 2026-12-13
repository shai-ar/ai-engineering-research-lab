"""Offline, fail-closed authorization boundary; no vendor runtime calls."""
from dataclasses import dataclass


class ToolDenied(PermissionError):
    pass


@dataclass(frozen=True)
class Grant:
    tenant: str
    agent: str
    tools: frozenset[str]


def authorize(grant: Grant, tenant: str, agent: str, tool: str) -> None:
    """Grant and identity must originate from trusted application context."""
    if (not all(type(v) is str and v for v in (tenant, agent, tool))
            or tenant != grant.tenant or agent != grant.agent
            or tool not in grant.tools):
        raise ToolDenied("tool call denied")


def invoke(grant, tenant, agent, tool, registry, arguments):
    authorize(grant, tenant, agent, tool)
    if tool not in registry:
        raise ToolDenied("tool call denied")
    return registry[tool](**arguments)
