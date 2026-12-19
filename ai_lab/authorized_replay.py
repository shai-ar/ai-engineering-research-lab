"""Authorization boundary for local journal access; not a dispatch coordinator."""
from ai_lab.precall_authorization import authorize, ToolDenied


def claim_authorized(journal, grant, tenant, agent, tool, session, operation, arguments):
    """Use a current trusted grant on every attempt, including completed replay.

    The caller must authenticate session ownership and validate arguments.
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
    if type(session) is not str or not session or session != authenticated_session:
        raise ToolDenied("session denied")
    journal.complete_matching(tenant, operation, {
        "agent": agent, "tool": tool, "session": session, "arguments": arguments,
    }, result)
