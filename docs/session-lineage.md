# Architecture decision: tenant-scoped session lineage

Date: 2026-12-14. Status: proposed in [PR #15](https://github.com/shai-ar/ai-engineering-research-lab/pull/15); tracks issue #7.

## Decision
Use SQLite transactions and a composite tenant/session key for an offline reference. Checkpoint updates compare the expected version atomically; forks copy a versioned snapshot into a new session and retain parent identity/version. The caller must authenticate and authorize the tenant before invoking the store. A tenant string is not an authentication credential.

## Failure contract
Missing, inaccessible and stale sessions raise SessionConflict. Malformed identifiers and version tokens are rejected before database binding. JSON objects must have string keys and JSON-compatible values. SQLite busy/locked errors become SessionBusy; other storage errors propagate. The configured lock wait is not a request deadline. Retry only within a caller-owned budget, re-read after ambiguous outcomes, and never assume external side effects are idempotent. A repeated successful checkpoint with the old version conflicts rather than duplicating the update.

## Alternatives and tradeoffs
In-memory state is simpler but loses restart recovery. An append-only event store provides richer historical audit and replay at greater schema and operational complexity. A distributed transactional database could support multi-host deployment but requires separate isolation, failover and consistency validation. SQLite minimizes dependencies and makes the synthetic experiment reproducible; it is not evidence of distributed production readiness.

## Reproduction and evidence
Run `python -m unittest discover -s tests -p test_session_lineage.py -v`. The prior head `8e474211d4e5225a23db1633bf44567b57fcee9c` passed seven session tests and 36 total tests ([CI job](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49205710997/job/151373479560)). Two additional methods exercise lock contention and invalid timeout configuration; verify current head CI before reporting results.

## Limitations and next gates
No live SDK integration, distributed consistency, encryption, complete immutable checkpoint history, crash-during-commit experiment, end-to-end cancellation or audit/redaction pipeline is demonstrated. Integrate with authenticated caller and governed handoff contracts only after review. Do not store secrets in synthetic state. Human approval and external side-effect idempotency remain separate contracts. No deployment claimed.
