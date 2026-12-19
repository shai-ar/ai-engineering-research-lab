"""Authorization boundary for local journal access; not a dispatch coordinator."""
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
