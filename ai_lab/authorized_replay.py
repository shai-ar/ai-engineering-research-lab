"""Authorization boundary for local journal access; not a dispatch coordinator."""
from ai_lab.precall_authorization import authorize, ToolDenied


def _request(agent, tool, session, arguments):
    return {"agent": agent, "tool": tool, "session": session, "arguments": arguments}


def authorize_session(grant, tenant, agent, tool, session, authenticated_session):
    """Authenticate the session before registry or journal access."""
    authorize(grant, tenant, agent, tool)
    if (type(session) is not str or not session
            or type(authenticated_session) is not str
            or session != authenticated_session):
        raise ToolDenied("session denied")


def claim_authorized(journal, grant, tenant, agent, tool, session, operation, arguments):
    """Trusted-only compatibility entry point; validate arguments and identity."""
    authorize(grant, tenant, agent, tool)
    return journal.claim(tenant, operation, _request(agent, tool, session, arguments))


def complete_authorized(journal, grant, tenant, agent, tool, session, operation,
                        arguments, result, *, authenticated_session):
    """Legacy completion after confirmed success; caller validates the result."""
    authorize_session(grant, tenant, agent, tool, session, authenticated_session)
    journal.complete_matching(tenant, operation,
                              _request(agent, tool, session, arguments), result)


def claim_authenticated(journal, grant, tenant, agent, tool, session, operation,
                        arguments, *, authenticated_session):
    """Reject untrusted session identity before any journal access or replay."""
    authorize_session(grant, tenant, agent, tool, session, authenticated_session)
    return journal.claim(tenant, operation, _request(agent, tool, session, arguments))


def claim_fenced_authenticated(journal, grant, tenant, agent, tool, session, operation,
                               arguments, *, authenticated_session):
    """Return a claimant epoch only for an authorized, newly claimed operation."""
    authorize_session(grant, tenant, agent, tool, session, authenticated_session)
    return journal.claim_fenced(tenant, operation, _request(agent, tool, session, arguments))


def complete_fenced_authorized(journal, grant, tenant, agent, tool, session, operation,
                               arguments, result, *, authenticated_session, epoch):
    """The trusted claimant must supply its original epoch after confirmed success."""
    authorize_session(grant, tenant, agent, tool, session, authenticated_session)
    journal.complete_fenced(tenant, operation, _request(agent, tool, session, arguments),
                            epoch, result)


def authorize_recovery(recovery_grant, tenant, operator):
    """Separate trusted recovery authority from the ordinary execution grant."""
    authorize(recovery_grant, tenant, operator, "reconcile_lookup")


def reconcile_fenced_authorized(journal, grant, tenant, agent, tool, session, operation,
                                arguments, result, *, authenticated_session,
                                expected_epoch, recovery_grant, operator):
    """Record confirmed recovery using independent operator authority and a CAS."""
    authorize_session(grant, tenant, agent, tool, session, authenticated_session)
    authorize_recovery(recovery_grant, tenant, operator)
    journal.reconcile_fenced(tenant, operation, _request(agent, tool, session, arguments),
                             expected_epoch, result)
from ai_lab.precall_authorization import authorize


def claim_authorized(journal, grant, tenant, agent, tool, session, operation, arguments):
    """Use a current trusted grant on every attempt, including completed replay.

    The caller must authenticate session ownership and validate arguments.
    A grant snapshot does not provide atomic revocation during a call.
    """
    authorize(grant, tenant, agent, tool)
    return journal.claim(tenant, operation, {
        "agent": agent, "tool": tool, "session": session, "arguments": arguments,
    })
