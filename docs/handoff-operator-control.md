# Tenant-scoped operator control for specialist handoffs

Status: proposed in [PR #25](https://github.com/shai-ar/ai-engineering-research-lab/pull/25); [issue #8](https://github.com/shai-ar/ai-engineering-research-lab/issues/8).

## Decision

An operator may need to stop a case without stopping other tenants' tasks. A handler's coroutine cancellation state is not authoritative: a cooperative handler can suppress cancellation or clear its own flag and return a late result. For explicit operation IDs, keep an independent cancellation decision in the trusted executor, keyed by tenant and operation. Mark it before requesting child-task cancellation, and reject results before normalization even when the child clears cancellation. Keep the reservation until cooperative cleanup terminates. Repeated operator requests are idempotent while active; unknown or finished operations return false only after authorization.

The application supplies trusted, opaque bounded operation IDs and an authenticated operator identity. The existing grant contract checks the separate `cancel_handoff` and `read_handoff_audit` permissions before lookup. The executor does not authenticate a person, issue grants or provide an approval UI. Explicit IDs are single-use per tenant during an executor lifetime; admission attempts, not malformed requests or denied controls, consume budget. The set of admitted IDs cannot exceed the configured positive-integer attempt budget. Restart does not preserve this state.

Diagnostic events for explicit operations carry tenant, opaque operation, inherited trace, fixed status and operator for a cancellation request. The tenant-filtered access method checks permission before returning immutable events. No tool output, arguments or exception details are retained. The existing global status view is trusted-only and must not be exposed to tenants. Shared bounded retention can evict another tenant's events; this is not durable, tamper-evident audit or a per-tenant retention guarantee. Use non-personal correlation identifiers in application context.

## Alternatives and limitations

Depending solely on handler cancellation is insufficient for result acceptance. Hard termination requires a process/sandbox protocol; the reference instead models cooperative asynchronous workers and suppresses their late results. Handlers that never terminate can retain capacity indefinitely; repeated caller cancellation and distributed cancellation require the existing bounded-cleanup work in [PR #26](https://github.com/shai-ar/ai-engineering-research-lab/pull/26) to be integrated rather than reinvented here. This local control does not roll back external effects. Durable operation identity, claimant fencing and external outcome recovery are separately developed in [PR #28](https://github.com/shai-ar/ai-engineering-research-lab/pull/28). A fresh permission snapshot is not atomic grant revocation.

## Reproduce

```sh
python -m unittest discover -s tests -p 'test_handoff*.py' -v
python -m unittest discover -s tests -p test_handoff_operator_control.py -v
```

Local Python 3.12.16 verification (2026-12-20): 12 existing handoff tests plus five new operator-control tests passed. Three repeated executions of the five new methods passed. Expanded discovery excluding the known local MCP stdio version mismatch ran 50 passing methods out of 51 discovered. The original MCP integration test is unchanged and remains mandatory in dependency-pinned CI. Cross-tenant controls, separate audit/cancel permissions, duplicate operation rejection, invalid limits, idempotent cancellation, suppressed/cleared cancellation, unaffected sibling, retained admission and bounded diagnostics are exercised. Individual test fixture data is synthetic.

Remaining: fresh current-head CI and maintainer review; coordinator and vendor SDK integration; durable control/audit/budget state; separation-of-duties authentication; distributed cancellation and external-effect reconciliation. No deployment claim.
