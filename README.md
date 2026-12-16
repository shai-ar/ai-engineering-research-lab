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

## Offline output normalization (review candidate)

[Issue #6](https://github.com/shai-ar/ai-engineering-research-lab/issues/6) · [Contract, limitations and reproduction](docs/output-normalization.md). Independent synthetic post-call validation; five isolated tests passed. Integrated revision [`ae202c4`](https://github.com/shai-ar/ai-engineering-research-lab/commit/ae202c4486fe32a73a7d6d34fd7ec3f9272b940c) passed [combined regression (34 tests)](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49131930034), [security verification](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49131930222) and [secret audit](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49131930213) on 2026-12-13. Maintainer review remains pending. No authorization or live SDK execution claimed.

## Combined offline composition evidence

[PR #20](https://github.com/shai-ar/ai-engineering-research-lab/pull/20), head `718d9c0bb28f1c8dccc5af2316871106ca533cef`: [regression and smoke steps passed](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49691799101/job/153067109168) on 2026-12-16. The PR records 42 tests, including denial before handler invocation, sensitive-field omission, malformed output rejection and timeout without retry. Reproduce with `python -m unittest discover -s tests -p test_authorization_normalization_composition.py -v`. The synthetic helper does not establish runtime coordinator or vendor SDK wiring. [PR #19](https://github.com/shai-ar/ai-engineering-research-lab/pull/19) parser-boundary coverage was subsequently integrated in PR #23; maintainer review remains pending. No deployment.


Parser-boundary integration candidate: the three existing regression methods from [PR #19](https://github.com/shai-ar/ai-engineering-research-lab/pull/19) (source revision `d4ea72b4910f672e7a8d231b7408b2469df151fe`) are included alongside the composition tests. Run `python -m unittest discover -s tests -p 'test_output_normalization*.py' -v` and `python -m unittest discover -s tests -v`. Combined CI passed on 2026-12-16 at [PR #23](https://github.com/shai-ar/ai-engineering-research-lab/pull/23) revision `4e7d528ba525382fadecd7105bd4ed5a7452fd8d`: [regression (45 tests) and smoke steps](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49724707437/job/153176363481), [security verification](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49724707453) and [secret audit](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49724707499). Maintainer review remains pending; no runtime wiring or deployment claim.

## Rights and responsible contributions

[Rights notice](NOTICE.md) · [Security policy](SECURITY.md) · [Contribution policy](CONTRIBUTING.md). Existing licenses and GitHub viewing and forking rights remain unaffected.

## Durable approval experiment

[Context-bound single-use approval](docs/context-approval.md) — synthetic release queue with atomic approval consumption; run `python -m ai_lab.context_approval`. No actual deployment or live model.
