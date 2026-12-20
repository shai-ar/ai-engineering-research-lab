"""Authorization boundary for local journal access; not a dispatch coordinator."""
from ai_lab.precall_authorization import authorize, ToolDenied


def claim_authorized(journal, grant, tenant, agent, tool, session, operation, arguments):
    """Use a current trusted grant on every attempt, including completed replay.

    Trusted-only compatibility entry point. Runtime callers should use
    claim_authenticated with identity derived from application context.
    The caller must validate arguments.
    A grant snapshot does not provide atomic revocation during a call.
    """
    authorize(grant, tenant, agent, tool)
    return journal.claim(tenant, operation, {
        "agent": agent, "tool": tool, "session": session, "arguments": arguments,
    })


def complete_authorized(journal, grant, tenant, agent, tool, session, operation,
                        arguments, result, *, authenticated_session):
    """Complete only after current authorization and confirmed external success.

    authenticated_session must come from trusted application context, not
    request data. Result validation remains the caller's responsibility.
    """
    authorize(grant, tenant, agent, tool)
    if (type(session) is not str or not session
            or type(authenticated_session) is not str
            or session != authenticated_session):
        raise ToolDenied("session denied")
    journal.complete_matching(tenant, operation, {
        "agent": agent, "tool": tool, "session": session, "arguments": arguments,
    }, result)


def claim_authenticated(journal, grant, tenant, agent, tool, session, operation,
                        arguments, *, authenticated_session):
    """Reject untrusted session identity before any journal access or replay."""
    authorize(grant, tenant, agent, tool)
    if (type(session) is not str or not session
            or type(authenticated_session) is not str
            or session != authenticated_session):
        raise ToolDenied("session denied")
    return claim_authorized(journal, grant, tenant, agent, tool, session,
                            operation, arguments)
