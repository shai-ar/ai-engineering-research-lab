# AI Engineering Research Lab

Reproducible engineering research from specification to agent orchestration, MCP and enterprise architecture. Part of the [engineering portfolio](https://github.com/shai-ar/engineering-portfolio).

[Engineering project board](https://github.com/users/shai-ar/projects/7) · [Portfolio roadmap](https://github.com/shai-ar/shai-ar/blob/main/ROADMAP.md)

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

[Issue #6](https://github.com/shai-ar/ai-engineering-research-lab/issues/6) · [Contract, limitations and reproduction](docs/output-normalization.md). Independent synthetic post-call validation; five isolated tests passed. Integrated revision [`ae202c4`](https://github.com/shai-ar/ai-engineering-research-lab/commit/ae202c4486fe32a73a7d6d34fd7ec3f9272b940c) passed [combined regression (34 tests)](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49131930034), [security verification](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49131930222) and [secret audit](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49131930213) on 2026-12-13. PR #11 merged on 2026-12-16. No authorization or live SDK execution claimed.

## Combined offline boundary review

[PR #20](https://github.com/shai-ar/ai-engineering-research-lab/pull/20) records 45 passing tests in 1.061 seconds at head `0633ac67fdebcd4c52a0408b51b702e76906486a`, tested merge `46d3b67ea665f85a914087e937aace245f66bc2c` ([regression job](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49733438957/job/153204740990), 2026-12-16). This recorded result includes the parser boundary tests from [PR #19](https://github.com/shai-ar/ai-engineering-research-lab/pull/19). The PR also records successful [security verification](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49733438930) and [secret audit](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49733439041). Evidence applies to that tested revision, not subsequent commits; duration is not a performance benchmark. Run `python -m unittest discover -s tests -p 'test_output_normalization*.py' -v` and `python -m unittest discover -s tests -p test_authorization_normalization_composition.py -v`. The historical 45-test revision exercised a test helper. The review branch now exposes `ai_lab.coordinator.invoke_lookup`, composing the existing authorization and normalization functions; composition tests call this entry point directly and include injected cancellation propagation. At head `8346e9479f9bd2c21033d72313677514b6f68d3a`, PR #20 records [46 passing tests in 1.210 seconds](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49830346575/job/153536325991) on 2026-12-16 (tested merge `4d9e99e6cc17e6594538cd023c6ab0f9d24013ac`), including all five coordinator boundary tests. [Security verification](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49830346856) and [secret audit](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49830346696) are recorded as successful in the PR. These are revision-specific results; subsequent changes require fresh CI. The synchronous boundary is complemented by `invoke_lookup_async`, which awaits one authorized handler and propagates cancellation without retry. Run `python -m unittest discover -s tests -p test_async_lookup.py -v`. Fresh CI is required for this asynchronous increment. Vendor SDK hooks, durable retries and recovery remain unverified. Maintainer review and deployment remain outstanding.

## Rights and responsible contributions

[Rights notice](NOTICE.md) · [Security policy](SECURITY.md) · [Contribution policy](CONTRIBUTING.md). Existing licenses and GitHub viewing and forking rights remain unaffected.

## Durable approval experiment

[Context-bound single-use approval](docs/context-approval.md) — synthetic release queue with atomic approval consumption; run `python -m ai_lab.context_approval`. No actual deployment or live model.
