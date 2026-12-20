"""Offline durable lookup coordinator; pending effects require reconciliation."""
from ai_lab.authorized_replay import (
    authorize_session, claim_fenced_authenticated, complete_fenced_authorized,
    authorize_recovery, reconcile_fenced_authorized,
)
from ai_lab.precall_authorization import ToolDenied, invoke
from ai_lab.output_normalization import normalize_output


def _check(grant, tenant, agent, tool, session, authenticated_session, arguments):
    authorize_session(grant, tenant, agent, tool, session, authenticated_session)
    if type(arguments) is not dict or arguments:
        raise ValueError("invalid lookup arguments")


def lookup(journal, grant, tenant, agent, tool, session, operation, registry,
           arguments, *, authenticated_session):
    """Dispatch only a new authorized claim; never retry an uncertain effect.

    Identity, grant and registry must come from trusted application context.
    This synthetic lookup accepts no arguments. Cached results were normalized
    before persistence; the journal is trusted local storage. The epoch is
    kept inside the trusted coordinator, never returned as a tool result.
    """
    _check(grant, tenant, agent, tool, session, authenticated_session, arguments)
    if tool not in registry:
        raise ToolDenied("tool call denied")
    # Use a fresh empty object: the caller's dict remains untrusted/mutable.
    arguments = {}
    state, result, epoch = claim_fenced_authenticated(journal, grant, tenant, agent, tool,
        session, operation, arguments, authenticated_session=authenticated_session)
    if state != "claimed":
        return state, result
    result = normalize_output(invoke(grant, tenant, agent, tool, registry, arguments))
    complete_fenced_authorized(journal, grant, tenant, agent, tool, session, operation,
        arguments, result, authenticated_session=authenticated_session, epoch=epoch)
    return "completed", result


def reconcile_lookup(journal, grant, tenant, agent, tool, session, operation,
                     arguments, *, authenticated_session, expected_epoch, confirmed_raw,
                     recovery_grant, operator):
    """Trusted operator recovery from independently confirmed synthetic output.

    No dispatch, retry, lease expiry or external-effect confirmation happens
    here. Application context must authenticate both session and operator,
    source the grants, and supply independently confirmed output and epoch.
    The recovery grant is distinct from ordinary execution authority; this
    function is not itself an identity provider or human approval UI.
    """
    _check(grant, tenant, agent, tool, session, authenticated_session, arguments)
    authorize_recovery(recovery_grant, tenant, operator)
    result = normalize_output(confirmed_raw)
    reconcile_fenced_authorized(journal, grant, tenant, agent, tool, session,
        operation, {}, result, authenticated_session=authenticated_session,
        expected_epoch=expected_epoch, recovery_grant=recovery_grant, operator=operator)
    return "completed", result
