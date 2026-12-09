"""Deterministic specialist orchestration with explicit evidence boundaries."""
from ai_lab.contracts import validate, allow_tool

def investigate(request, permissions, scopes, records):
    validate(request, permissions)
    if not allow_tool("usage.read", scopes):
        raise PermissionError("usage access denied")
    if len(records)>10000:
        raise ValueError("record budget exceeded")
    counts={}
    for row in records:
        if row["tenant"]==request.tenant:
            event=row["id"]
            counts[event]=counts.get(event,0)+1
    duplicates=sorted(k for k,v in counts.items() if v>1)
    specialists={
        "billing":lambda:{"duplicate_ids":duplicates},
        "security":lambda:{"mode":"read-only","tenant":request.tenant},
        "reliability":lambda:{"unique_events":len(counts),"replay_candidates":len(duplicates)}
    }
    if any(role not in specialists for role in request.roles):
        raise ValueError("unsupported specialist")
    return {"results":{role:specialists[role]() for role in request.roles},"source":"synthetic records","execution":"deterministic"}
