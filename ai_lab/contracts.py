"""Executable requirements for SPEC-001; trusted identity supplied upstream."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Request:
    tenant: str
    domain: str
    query: str
    roles: tuple[str, ...]

def validate(request, permissions):
    if not isinstance(request, Request):
        raise ValueError("invalid request")
    if not all(isinstance(v,str) and v.strip() for v in (request.tenant,request.domain,request.query)):
        raise ValueError("missing field")
    if request.domain!="telecom" or len(request.query)>1024:
        raise ValueError("unsupported domain or query")
    roles=request.roles
    if not isinstance(roles,tuple) or not 1<=len(roles)<=4 or not all(isinstance(r,str) for r in roles) or len(set(roles))!=len(roles):
        raise ValueError("invalid roles")
    if not set(roles)<=set(permissions.get(request.tenant,())):
        raise PermissionError("role denied")
    return request

def allow_tool(name, scopes):
    return isinstance(name,str) and name in {"usage.read","tariff.read","findings.read"} and name in scopes
