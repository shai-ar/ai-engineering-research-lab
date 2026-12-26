# AI Engineering Research Lab

Reproducible engineering research from specification to agent orchestration, MCP and enterprise architecture. Part of the [engineering portfolio](https://github.com/shai-ar/engineering-portfolio).

[Engineering project board](https://github.com/users/shai-ar/projects/7) · [Portfolio roadmap](https://github.com/shai-ar/engineering-intelligence-lab/blob/main/ROADMAP.md)

## Featured experiment: fail-closed coordinator

[Architecture diagram and decision record](docs/coordinator-architecture.md) · [Implementation](ai_lab/coordinator.py) · [Tests](tests/test_coordinator.py)

Run `python -m ai_lab.coordinator`. The deterministic coordinator requests human review only after unanimous explicit passes; deployment is never authorized. [Verified regression](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/48274038274).

## Start here
- [20 engineering patterns](docs/patterns.md)
- [Specification: revenue assurance agent team](specs/revenue-assurance.md)
- [Executable specification and policy engine](ai_lab/contracts.py)
- [Acceptance tests](tests/test_contracts.py)

Install the AI dependencies before running the full regression suite (CI verified on Python 3.14).

The initial offline reference has been extended with a verified local MCP transport and an opt-in Anthropic API workflow; neither is a production deployment. Research patterns are explicitly distinguished from implemented features. No production or independent review claims.

[Parent engineering portfolio](https://github.com/shai-ar/engineering-portfolio)

## AI-native product and system design

- [Claude Code engineering constitution](https://github.com/shai-ar/ai-engineering-research-lab/blob/main/CLAUDE.md)
- [Specialist agents and reusable skills](https://github.com/shai-ar/ai-engineering-research-lab/tree/main/.claude)
- [Product and system design playbook: 40 patterns](https://github.com/shai-ar/ai-engineering-research-lab/blob/main/docs/product-system-design.md)

Configuration and architecture examples; live Claude Code execution not verified.

## Runnable investigation and integration experiments

- `python -m ai_lab.demo` — local durable investigation
- [Implementation evidence and limitations](docs/implementation-evidence.md)
- [Optional local MCP adapter](docs/mcp-local.md)
- [High-volume capacity study](docs/capacity-study.md)

The local MCP adapter has passed actual stdio integration testing. Live model execution remains unverified.

## Verified MCP runtime and agent orchestration

[![Specification regression](https://github.com/shai-ar/ai-engineering-research-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/shai-ar/ai-engineering-research-lab/actions/workflows/ci.yml)

**Evidence:** [CI run #25, 2026-12-09](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/48214254630), [tested commit](https://github.com/shai-ar/ai-engineering-research-lab/commit/4761226b0c4cb3bae217c93c91ce171ae48e9e69).

- Eight regression tests passed in 0.469 seconds (test suite duration, not a throughput benchmark).
- Actual MCP subprocess initialization, tool discovery and invocation passed; standalone client returned the expected synthetic duplicate usage evidence.
- Four-call specialist/supervisor orchestration passed with mocked model responses. No live Anthropic calls or native Claude Code agent-team execution verified.
- Historical run dependencies: MCP 1.12.4 with Pydantic 2.13.5; Anthropic SDK 0.64.0. See current [dependency manifest](requirements-ai.txt) for subsequent security updates. Transitive dependencies are not fully locked.
- Nonfatal Pydantic forward-reference and checkout action runtime warnings remain.

### Reproduce locally

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-ai.txt
python -m unittest discover -s tests -v
python -m ai_lab.mcp_client
```

Observed MCP output:

```json
{"duplicates": ["usage-1"], "source": "synthetic"}
```

For optional live execution, configure ANTHROPIC_API_KEY securely in the local environment and set ANTHROPIC_MODEL to an available model ID, then run `python -m ai_lab.live_team`. This can incur API charges. Never commit credentials.

Source: [MCP client](ai_lab/mcp_client.py), [server](ai_lab/mcp_server.py), [specialist team](ai_lab/live_team.py), [integration tests](tests/test_live_team.py).

## Offline pre-call authorization (merged reference)

[Decision and limitations](docs/precall-authorization.md) · [Implementation](ai_lab/precall_authorization.py) · [Tests](tests/test_precall_authorization.py). Run `python -m unittest discover -s tests -p test_precall_authorization.py -v`. [PR #12](https://github.com/shai-ar/ai-engineering-research-lab/pull/12) merged on 2026-12-13. Combined offline regression evidence is recorded in [PR #11](https://github.com/shai-ar/ai-engineering-research-lab/pull/11). Vendor-specific SDK integration and live execution remain unverified. Tracks [issue #6](https://github.com/shai-ar/ai-engineering-research-lab/issues/6).

## Offline output normalization (merged reference)

[Issue #6](https://github.com/shai-ar/ai-engineering-research-lab/issues/6) · [Contract, limitations and reproduction](docs/output-normalization.md). Independent synthetic post-call validation; five isolated tests passed. Integrated revision [`ae202c4`](https://github.com/shai-ar/ai-engineering-research-lab/commit/ae202c4486fe32a73a7d6d34fd7ec3f9272b940c) passed [combined regression (34 tests)](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49131930034), [security verification](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49131930222) and [secret audit](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49131930213) on 2026-12-13. PR #11 merged on 2026-12-16. Run `python -m unittest discover -s tests -p test_output_normalization.py -v` for isolated normalization coverage. This contract does not authorize calls; see [PR #20](https://github.com/shai-ar/ai-engineering-research-lab/pull/20) for integration with pre-call authorization. Live SDK execution remains unverified.

## Combined offline boundary review

[PR #20](https://github.com/shai-ar/ai-engineering-research-lab/pull/20) composes the merged authorization and normalization contracts through `ai_lab.coordinator.invoke_lookup` and `invoke_lookup_async`. The async boundary awaits one authorized handler and propagates cancellation without retry. Regression coverage includes denial before registry access, malformed output, redaction, parser limits and task cleanup.

Run `python -m unittest discover -s tests -v` after installing `requirements-ai.txt`; target asynchronous coverage with `python -m unittest discover -s tests -p test_async_lookup.py -v`.

Historical synchronous revision `8346e9479f9bd2c21033d72313677514b6f68d3a`: [46 tests passed](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49830346575/job/153536325991). See PR #20 for revision-specific CI and review status. Vendor SDK integration, durable retries and recovery remain separate outstanding work; no deployment claimed.

## Rights and responsible contributions

[Rights notice](NOTICE.md) · [Security policy](SECURITY.md) · [Contribution policy](CONTRIBUTING.md). Existing licenses and GitHub viewing and forking rights remain unaffected.

## Durable approval experiment

[Context-bound single-use approval](docs/context-approval.md) — synthetic release queue with atomic approval consumption; run `python -m ai_lab.context_approval`. No actual deployment or live model.

## Tenant-scoped session persistence (merged reference)

[Implementation](ai_lab/session_lineage.py) · [Regression tests](tests/test_session_lineage.py) · [Merged research PR #15](https://github.com/shai-ar/ai-engineering-research-lab/pull/15) · [Acceptance criteria #7](https://github.com/shai-ar/ai-engineering-research-lab/issues/7).

Run `python -m unittest discover -s tests -p test_session_lineage.py -v`. The standard-library SQLite reference uses tenant-scoped identifiers, atomic optimistic checkpoints and independent fork snapshots. Storage contention raises `SessionBusy`; callers must bound retries and re-read state before retrying ambiguous outcomes. The configurable SQLite lock wait defaults to five seconds (0–60 seconds supported); this is not an end-to-end deadline. Stale versions raise `SessionConflict`. No automatic retry or external side-effect idempotency is provided.

The follow-on [durable checkpoint and operation-journal PR #24](https://github.com/shai-ar/ai-engineering-research-lab/pull/24) merged into `main` on 2026-12-21 at `2050c2ebb2070a640fe78e041f9ad2617acece14`. Its reviewed head `4dc3e847b6e76fc3b394ff71a06e7bc4a89f37ec` passed specification regression, security verification and secret audit. Reproduce the added persistence coverage with `python -m unittest discover -s tests -p test_session_checkpoints.py -v` and `python -m unittest discover -s tests -p test_operation_journal.py -v`. The journal supports tenant-scoped claims, request fingerprints, completed-result replay and pending-state recovery; uncertain external effects require explicit trusted reconciliation and are not exactly-once.

The dependent [authorized completion identity PR #28](https://github.com/shai-ar/ai-engineering-research-lab/pull/28) remains open, draft and unmerged at `9f3b8d6b4adcff5ece351a73d567458ee73c3ece`. Against current `main` (`ea4d57566abc0748bcb6a90666df49250c1d92f0`) it is diverged 39 commits ahead / 3 behind, with merge base `236cbdda724b8932f7392780f982f314738b121a`; GitHub reports it non-mergeable. Its exact-head specification regression, security verification and secret audit passed ([51274164814](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/51274164814), [51274164758](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/51274164758), [51274164735](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/51274164735)). These checks do not validate integration with current `main`.

The offline host adapter derives tenant, agent, tool, session and grant from one resolver-produced authenticated context and rejects malformed or mismatched context before journal/registry side effects. Vendor SDK identity sourcing, coordinator integration, atomic grant revocation, authenticated operator approval, durable audit and external-effect reconciliation remain unverified. Reconcile the branch without rewriting history, inspect the complete resulting diff, rerun all three checks on the resulting exact head, then obtain maintainer review. No deployment is claimed.

### Late-result cancellation follow-up

[PR #26](https://github.com/shai-ar/ai-engineering-research-lab/pull/26) remains open, non-draft and unmerged at `a872da01cc998c931104bd4c5ee849c44d0cf03e`. Current `main` is `ea4d57566abc0748bcb6a90666df49250c1d92f0`; the branch is diverged 40 commits ahead / 10 behind, with merge base `7a20736068a7e85743bd24fcd75e5ee035aeb2f6`. The exact-head push-triggered specification regression, security verification and secret audit passed ([50890081491](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/50890081491), [50890081443](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/50890081443), [50890081438](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/50890081438)); the exact-head `pull_request` workflow lookup returned no runs. These results validate the source head only, not a merge candidate. Reconcile the existing branch with current `main` without rewriting history, inspect the full six-path diff, rerun focused and full regressions plus all three workflows on the resulting exact head, then obtain maintainer review. The process-local admission limit and cooperative cleanup are not durable cancellation or external-side-effect rollback.

These are local SQLite and offline reference implementations. Caller authentication outside the adapter contract, distributed durability, encryption, immutable historical checkpoint retention, end-to-end cancellation, external exactly-once side effects and production deployment are not established.