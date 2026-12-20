"""Offline durable lookup coordinator; pending effects require reconciliation."""
from ai_lab.authorized_replay import claim_authenticated, complete_authorized
from ai_lab.precall_authorization import authorize, ToolDenied, invoke
from ai_lab.output_normalization import normalize_output


def lookup(journal, grant, tenant, agent, tool, session, operation, registry,
           arguments, *, authenticated_session):
    """Dispatch only a new authorized claim; never retry an uncertain effect.

    Identity, grant and registry must come from trusted application context.
    This synthetic lookup accepts no arguments. Cached results were normalized
    before persistence; the journal is trusted local storage.
    """
    authorize(grant, tenant, agent, tool)
    if type(session) is not str or not session or type(authenticated_session) is not str or session != authenticated_session:
        raise ToolDenied("session denied")
    if type(arguments) is not dict or arguments:
        raise ValueError("invalid lookup arguments")
    if tool not in registry:
        raise ToolDenied("tool call denied")
    state, result = claim_authenticated(journal, grant, tenant, agent, tool,
        session, operation, arguments, authenticated_session=authenticated_session)
    if state != "claimed":
        return state, result
    result = normalize_output(invoke(grant, tenant, agent, tool, registry, arguments))
    complete_authorized(journal, grant, tenant, agent, tool, session, operation,
        arguments, result, authenticated_session=authenticated_session)
    return "completed", result
