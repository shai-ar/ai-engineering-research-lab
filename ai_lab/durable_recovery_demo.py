"""Runnable synthetic revenue-assurance lookup with explicit recovery.

No account, model, network, real customer data or external payment action.
"""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from ai_lab.durable_lookup import lookup, reconcile_lookup
from ai_lab.operation_journal import OperationJournal
from ai_lab.precall_authorization import Grant, ToolDenied


def run_scenario():
    tenant, agent, tool, session, operation = "synthetic-billing", "review-agent", "read", "session-a", "lookup-1"
    grant = Grant(tenant, agent, frozenset({tool}))
    reviewer = Grant(tenant, "recovery-operator", frozenset({"reconcile_lookup"}))
    external_records = []
    audit = []

    def lost_response():
        # Represents a successful synthetic upstream lookup whose response is lost.
        external_records.append('{"status":"ok","count":2,"email":"synthetic-only"}')
        raise TimeoutError("simulated lost response")

    def attempt(journal, current=grant):
        return lookup(journal, current, tenant, agent, tool, session, operation,
                      {tool: lost_response}, {}, authenticated_session=session)

    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "operations.db"
        journal = OperationJournal(path)
        try:
            attempt(journal)
        except TimeoutError:
            audit.append("response_lost")
        else:
            raise AssertionError("fixture did not lose response")

        reopened = OperationJournal(path)
        pending = attempt(reopened)
        audit.append(pending[0])
        try:
            attempt(reopened, Grant("different-tenant", agent, frozenset({tool})))
        except ToolDenied:
            audit.append("cross_tenant_denied")
        else:
            raise AssertionError("cross-tenant access was not denied")

        # Explicit trusted fixture confirmation, not a model or automatic retry.
        request = {"agent": agent, "tool": tool, "session": session, "arguments": {}}
        epoch = reopened.pending_epoch(tenant, operation, request)
        confirmed = reconcile_lookup(reopened, grant, tenant, agent, tool, session,
            operation, {}, authenticated_session=session, expected_epoch=epoch,
            confirmed_raw=external_records[0], recovery_grant=reviewer, operator="recovery-operator")
        audit.append("operator_reconciled")
        replay = attempt(OperationJournal(path))
        audit.append("completed_replay")
        return {"scenario": "synthetic_revenue_assurance", "pending": pending[0],
                "reconciled": confirmed[1], "replay": replay[1],
                "upstream_invocations": len(external_records), "audit_events": audit}


if __name__ == "__main__":
    print(json.dumps(run_scenario(), indent=2, sort_keys=True))
