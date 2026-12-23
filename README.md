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

### Host-owned invocation identity adapter

The dependent [PR #28](https://github.com/shai-ar/ai-engineering-research-lab/pull/28) adds an offline `TrustedLookupAdapter` contract: a host-installed resolver derives the grant, tenant, agent, tool and session together from one authenticated invocation context. The adapter accepts no separate caller-supplied identity overrides and rejects malformed or mismatched context before journal access or dispatch. The host must own the resolver and must not expose the adapter to tool callers. This is not vendor SDK authentication. Focused reproduction: `python -m unittest discover -s tests -p test_durable_lookup.py -v`. The corrected adapter implementation and README revision at `6582f2da4950e1c86e207397f59d01b12ae52232` passed the exact-head [114-test specification regression](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/51120511553), [security verification](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/51120511428) and [secret audit](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/51120511525). The full-suite log confirms all three host-adapter regressions passed. These checks are revision-specific and must be rerun after subsequent changes. Keep PR #28 draft until maintainers review the trust boundary.

The subsequent source-cleanup revision [`5d3eb06`](https://github.com/shai-ar/ai-engineering-research-lab/commit/5d3eb06e3f153e6bb08af162cf6dfa51db850e34) removes a redundant trailing `claim_authorized` redefinition without changing the adapter contract. Its exact-head [specification regression](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/51236909971) passed 115 tests in 0.869s, including MCP stdio; [security verification](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/51236909977) and [secret audit](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/51236910026) also succeeded. The MCP client and coordinator smoke commands completed; the coordinator retained `deployment_authorized: false` and `recommendation: human_review`. Reproduce the full suite with `python -m unittest discover -s tests -v`. This is offline component evidence, not maintainer approval, vendor SDK authentication or deployment.

Historical synchronous revision `8346e9479f9bd2c21033d72313677514b6f68d3a`: [46 tests passed](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49830346575/job/153536325991). See PR #20 for revision-specific CI and review status. Vendor SDK integration, durable retries and recovery remain separate outstanding work; no deployment claimed.

## Rights and responsible contributions

[Rights notice](NOTICE.md) · [Security policy](SECURITY.md) · [Contribution policy](CONTRIBUTING.md). Existing licenses and GitHub viewing and forking rights remain unaffected.

## Durable approval experiment

[Context-bound single-use approval](docs/context-approval.md) — synthetic release queue with atomic approval consumption; run `python -m ai_lab.context_approval`. No actual deployment or live model.

## Tenant-scoped session persistence

[Implementation](ai_lab/session_lineage.py) · [Regression tests](tests/test_session_lineage.py) · [Merged research PR #15](https://github.com/shai-ar/ai-engineering-research-lab/pull/15) · [Merged checkpoint PR #24](https://github.com/shai-ar/ai-engineering-research-lab/pull/24) · [Acceptance criteria #7](https://github.com/shai-ar/ai-engineering-research-lab/issues/7).

The original session-lineage research PR #15 merged on 2026-12-20 at `2afa5e739f2894d6a22f5985e9b035e02776f625`. The later tenant-scoped checkpoint integration PR #24 merged on 2026-12-21 at `2050c2ebb2070a640fe78e041f9ad2617acece14`; its reviewed head passed specification regression, security verification and secret audit. Run `python -m unittest discover -s tests -p test_session_lineage.py -v` and `python -m unittest discover -s tests -p test_session_checkpoints.py -v`. The standard-library SQLite reference uses tenant-scoped identifiers, atomic optimistic checkpoints and independent fork snapshots. Storage contention raises `SessionBusy`; callers must bound retries and re-read state before retrying ambiguous outcomes. Caller authentication, encryption, distributed consistency, complete historical checkpoint retention and production deployment remain outside this experiment. Durable operation identity and trusted completion are tracked separately in [PR #28](https://github.com/shai-ar/ai-engineering-research-lab/pull/28).
