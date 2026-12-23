# ADR: claimant fencing and explicit recovery of uncertain operations

Status: proposed in [PR #28](https://github.com/shai-ar/ai-engineering-research-lab/pull/28), based on the durable journal in [PR #24](https://github.com/shai-ar/ai-engineering-research-lab/pull/24). Related requirements: [authorization #6](https://github.com/shai-ar/ai-engineering-research-lab/issues/6) and [durable session #7](https://github.com/shai-ar/ai-engineering-research-lab/issues/7).

## Problem and decision

An operation may have succeeded externally while its response was lost. Blindly retrying a pending operation can duplicate effects. Matching the original tenant, operation and request fingerprint alone does not distinguish an old execution owner from a newer reconciliation owner.

Use a monotonically increasing, local SQLite claimant epoch. The new claim returns epoch 1 only to the trusted coordinator. Repeated claims return pending or completed data without an epoch. Explicit ownership transfer uses a compare-and-set on the pending state, fingerprint and expected epoch. Both completion and trusted operator reconciliation use the same identity and epoch conditions; reconciliation increments the epoch and persists the confirmed result in one transaction. Thus a stale claimant's completion cannot overwrite a reconciled result. An epoch is not an authentication credential.

The journal migrates the existing schema under a serialized SQLite transaction. Existing records remain unfenced and readable through the trusted legacy APIs; mixing old and new claim/completion modes fails closed. Stop old binaries before migration: an unmodified old binary does not enforce the new fence, and its positional INSERT is incompatible with the new schema. Back up the database before migration. No live migration or rollback tooling is supplied.

## Interfaces and threat boundary

- Agent supplies only the bounded request; application context supplies authenticated session identity, current execution grant, tenant and registry.
- Coordinator calls the canonical authorization and normalization components. It never exposes claimant epochs to the agent.
- Reconciliation uses a separate permission (`reconcile_lookup`) bound to a trusted operator and tenant, in addition to the execution grant and authenticated session. Output is normalized before any journal mutation. The application must authenticate the operator, enforce separation of duties and independently verify the upstream result. The offline fixture represents this confirmation; it is not a human approval system.
- Low-level journal inspection and transfer remain trusted-only. Transferring an epoch does not authorize dispatch or prove what an upstream system did. No automatic lease expiration, retry or takeover.
- Legacy unfenced rows are not silently upgraded or replayed by the fenced coordinator. Storage access and schema changes must be restricted to trusted application code.
- Authorization snapshots are not atomically coupled to the SQLite transaction or live permission revocation. A real external system would need its own idempotency key and fencing/effect reconciliation. This ADR does not promise exactly-once effects.
- Normalized lookup output removes the fixture's email field; the demonstration emits event names, not raw upstream results. This is not a durable audit trail, production observability or generalized PII sanitation.

## Alternatives and tradeoffs

| Alternative | Tradeoff |
| --- | --- |
| Identity-bound completion only | Simpler but cannot reject a stale claimant after reassignment. |
| Time-based lease and automatic retry | Improves availability but can duplicate effects after a lost response or clock skew. Requires downstream fencing. |
| Local epoch plus explicit reconciliation (chosen) | Fail-closed on uncertainty and restart; operator effort and reduced availability until result is confirmed. |
| External transactional outbox / durable workflow engine | Appropriate for production distribution but requires explicit effect protocol, infrastructure and failure testing not present in this offline reference. |

## Reproduce

From the checkout containing this ADR (Python standard library only for this slice):

```sh
python -m ai_lab.durable_recovery_demo
python -m unittest discover -s tests -p test_claimant_fencing.py -v
python -m unittest discover -s tests -p test_durable_recovery_demo.py -v
```

The example is a synthetic revenue-assurance lookup, not a financial transaction. The deterministic fixture observes one invocation, two matching usage records, a pending restart, a cross-tenant denial, explicit recovery and identical redacted replay. Tests also cover legacy-schema migration, competing transfers, concurrent claims, malformed epochs, stale/invalid completion, invalid output, unauthorized recovery and duplicate completion.

## Local verification and limitations (2026-12-20)

The prior review head `f289e45dfa0aedd03c39a1388b548f619bf22212` was reconstructed from connector-fetched blobs with their Git hashes verified. On Python 3.12.16, the focused baseline had 33 passing methods; the new focused suite had 41 passing methods, including eight added fencing and scenario methods. Five repeated runs of the seven fencing methods passed. Source compilation and the runnable scenario succeeded. The expanded repository test discovery executed 67 methods: 66 passed; the MCP stdio test errored because the local MCP 1.29.0 environment did not contain `mcp.server.mcpserver`. The same failure reproduced on the unchanged prior head. The manifest pins MCP 2.3.0; the local environment was not a clean dependency-pinned installation. Explicitly excluding that one environment-specific integration test gave 66 passing methods. The excluded test remains in the suite and fresh pinned CI is mandatory. The prior head passed the three recorded GitHub workflows; those do not establish success for this increment.

Remaining acceptance: current-head CI, maintainer review, authenticated SDK context and async dispatch integration, atomic permission revocation, external-effect protocol, durable audit and operator approval UX. No production deployment or independent human review is claimed.
