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


def lookup_from_context(journal, grant, tenant, agent, tool, session, operation,
                        registry, arguments, invocation_context, *,
                        session_identity_resolver):
    """Resolve identity from a host-authenticated context before journal access.

    The resolver is a trusted dependency installed by the SDK/application
    adapter. It must derive identity from authenticated invocation metadata,
    never from tool arguments, user text, or a request-supplied session field.
    This offline seam does not implement a vendor SDK or authenticate context.
    """
    if not callable(session_identity_resolver):
        raise ToolDenied("session denied")
    authenticated_session = session_identity_resolver(invocation_context)
    if type(authenticated_session) is not str or not authenticated_session:
        raise ToolDenied("session denied")
    return lookup(journal, grant, tenant, agent, tool, session, operation,
                  registry, arguments, authenticated_session=authenticated_session)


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


from dataclasses import dataclass
from ai_lab.precall_authorization import Grant


@dataclass(frozen=True)
class AuthenticatedLookupContext:
    """Identity material resolved from one host-authenticated invocation."""

    grant: Grant
    tenant: str
    agent: str
    tool: str
    session: str


class TrustedLookupAdapter:
    """Host-owned adapter; never expose this object or resolver to tool callers.

    The host installs the resolver from its authenticated SDK/coordinator
    integration. All authorization identity fields are returned together from
    that one invocation context; this method accepts no caller-supplied
    tenant, principal, tool, session, or grant overrides. This is an offline
    adapter contract, not a vendor SDK authenticator.
    """

    def __init__(self, identity_resolver):
        if not callable(identity_resolver):
            raise ToolDenied("invocation context denied")
        self.__identity_resolver = identity_resolver

    def lookup(self, journal, operation, registry, arguments, invocation_context):
        identity = self.__identity_resolver(invocation_context)
        if (type(identity) is not AuthenticatedLookupContext
                or type(identity.grant) is not Grant
                or not all(type(value) is str and value for value in (
                    identity.tenant, identity.agent, identity.tool, identity.session
                ))):
            raise ToolDenied("invocation context denied")
        return lookup(
            journal, identity.grant, identity.tenant, identity.agent,
            identity.tool, identity.session, operation, registry, arguments,
            authenticated_session=identity.session,
        )
