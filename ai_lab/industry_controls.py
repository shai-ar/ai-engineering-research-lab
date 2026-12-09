"""Offline agent workflow controls, independent of any vendor SDK."""
from dataclasses import dataclass

def intercept(tool, allowed):
    if type(tool) is not str or tool not in allowed:
        raise PermissionError("tool denied")
    return tool

def normalize_output(value):
    if type(value) is not dict or set(value) != {"count","source"} or type(value["count"]) is not int or not 0 <= value["count"] <= 10000 or value["source"] != "synthetic":
        raise ValueError("unexpected evidence")
    return dict(value)

@dataclass(frozen=True)
class Context:
    tenant: str
    scopes: frozenset
    depth: int

def handoff(parent, tenant, requested, max_depth=3):
    if tenant != parent.tenant or parent.depth >= max_depth or not requested <= parent.scopes:
        raise PermissionError("handoff denied")
    return Context(tenant, frozenset(requested), parent.depth+1)

def fork_snapshot(state, allowed_keys):
    if any(type(k) is not str or type(v) not in (str,int,bool,type(None)) for k,v in state.items()):
        raise ValueError("scalar snapshot required")
    return {k:v for k,v in state.items() if k in allowed_keys}

def reserve_budget(remaining, cost):
    if type(remaining) is not int or type(cost) is not int or not 0 < cost <= remaining:
        raise ValueError("budget exhausted")
    return remaining-cost
