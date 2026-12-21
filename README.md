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

[Issue #6](https://github.com/shai-ar/ai-engineering-research-lab/issues/6) · [Contract, limitations and reproduction](docs/output-normalization.md). Independent synthetic post-call validation; five isolated tests passed. Integrated revision [`ae202c4`](https://github.com/shai-ar/ai-engineering-research-lab/commit/ae202c4486fe32a73a7d6d34fd7ec3f9272b940c) passed [combined regression (34 tests)](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49131930034), [security verification](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49131930222) and [secret audit](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49131930213) on 2026-12-13. PR #11 is merged; combined coordinator integration is tracked separately in [PR #20](https://github.com/shai-ar/ai-engineering-research-lab/pull/20). Live SDK execution remains unverified.

## Rights and responsible contributions

[Rights notice](NOTICE.md) · [Security policy](SECURITY.md) · [Contribution policy](CONTRIBUTING.md). Existing licenses and GitHub viewing and forking rights remain unaffected.

## Durable approval experiment

[Context-bound single-use approval](docs/context-approval.md) — synthetic release queue with atomic approval consumption; run `python -m ai_lab.context_approval`. No actual deployment or live model.

## Durable session and operation recovery (review candidate)

[Issue #7](https://github.com/shai-ar/ai-engineering-research-lab/issues/7) · [PR #24](https://github.com/shai-ar/ai-engineering-research-lab/pull/24). Local SQLite checkpoints use tenant-scoped identifiers, atomic version checks and independent fork copies. The operation journal atomically claims request identities and replays completed results; pending operations require reconciliation rather than blind retry.

```sh
python -m unittest discover -s tests -p test_session_checkpoints.py -v
python -m unittest discover -s tests -p test_operation_journal.py -v
```

[Checkpoint revision regression](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/49924723137/job/153872379159): 38 tests passed on 2026-12-16. Journal and documentation revisions require separate CI evidence. SQLite assumes trusted authenticated callers and local storage; no distributed durability, exactly-once external effects, automated reconciliation or deployment is claimed.

The lost-response regression models a synthetic external effect followed by a timeout, reopening the journal without redispatch, tenant-scoped completion and explicit reconciliation before replay. This is a component test, not a coordinator integration or external exactly-once guarantee. See PR #24 for revision-specific CI.

[Lost-response revision CI](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/50442322290) — all three workflows succeeded for `1b2260961eb6f299a10b1d75d96aba71f2315ed2` on 2026-12-19. This evidence applies to that revision; subsequent documentation changes require fresh checks. Authorization before cached-result replay remains an integration gate.

### Authorized journal access

`ai_lab.authorized_replay.claim_authorized` checks the current trusted grant before journal access, including completed replay. The fingerprint includes agent, tool, session and arguments. Run `python -m unittest discover -s tests -p test_authorized_replay.py -v`. The legacy claim entry point is trusted-only. Use `claim_authenticated` with a trusted application session identity before journal access; callers must validate arguments and supply a fresh grant; atomic revocation, coordinator dispatch, result normalization and claimant fencing are not implemented by this adapter. Fresh CI and review required.


### Durable completion identity binding (review increment)

The authorized completion adapter checks the current tool grant and trusted
session identity before an atomic SQLite update matches the original request
fingerprint and pending state. Rejected completion does not create an operation.
The low-level journal API remains trusted-only; runtime wiring, claimant fencing,
atomic grant revocation and external-effect reconciliation remain open.

Reproduce offline:

```bash
python -m unittest discover -s tests -p test_completion_trust_boundary.py -v
```

See [PR #28](https://github.com/shai-ar/ai-engineering-research-lab/pull/28)
and [issue #6](https://github.com/shai-ar/ai-engineering-research-lab/issues/6).

### Authenticated claim and replay (review increment)

`claim_authenticated` rejects missing, malformed or mismatched session identity before journal access, including cached replay. The existing claim API remains trusted-only for compatibility. Reproduce with `python -m unittest discover -s tests -p test_authenticated_claim.py -v`. The test uses a local SQLite journal and a spy; coordinator dispatch wiring and trusted identity sourcing remain outstanding. No live SDK or deployment claim.

### Tenant isolation and failed completion recovery (review increment)

The local SQLite regression covers identical session and operation identifiers across tenants, denied cross-tenant journal access, replay after reopening, and preservation of pending state after a non-finite result is rejected. Duplicate completion must preserve the original result.

```sh
python -m unittest discover -s tests -p test_tenant_recovery_boundary.py -v
```

Revision [`3a200f29`](https://github.com/shai-ar/ai-engineering-research-lab/commit/3a200f29eaa3c3e68dd67bfe694077ea04117e91) passed [specification regression](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/50585251432), [security verification](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/50585251463) and [secret audit](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/50585251467) on 2026-12-20. These are revision-specific workflow results, not evidence of distributed durability or coordinator integration. See [PR #28](https://github.com/shai-ar/ai-engineering-research-lab/pull/28) for remaining gates and fresh checks.

### Durable synthetic lookup coordinator (draft)

`ai_lab.durable_lookup.lookup` composes authenticated claims, the existing pre-call authorization and output normalization contracts, and identity-bound completion. Only a newly claimed operation dispatches; pending operations require explicit reconciliation and completed operations replay the redacted result. The synthetic lookup accepts an empty argument object only. The caller supplies trusted identity, grant and registry. The original implementation revision [f289e45](https://github.com/shai-ar/ai-engineering-research-lab/commit/f289e45dfa0aedd03c39a1388b548f619bf22212) passed [specification regression](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/50606682295), [security verification](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/50606682376) and [secret audit](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/50606682332). The claimant-fenced revision below requires fresh CI.

```sh
python -m unittest discover -s tests -p test_durable_lookup.py -v
```

[PR #28](https://github.com/shai-ar/ai-engineering-research-lab/pull/28) tracks this draft and revision-specific CI. [PR #20](https://github.com/shai-ar/ai-engineering-research-lab/pull/20) remains the separate synchronous/asynchronous boundary review. Fresh CI and maintainer review required.

### Claimant fencing and explicit operator recovery (draft)

[Decision record, threat boundary and validation](docs/claimant-fencing.md) · [Runnable synthetic revenue-assurance scenario](ai_lab/durable_recovery_demo.py) · [Fencing regressions](tests/test_claimant_fencing.py). New operations carry an internal claimant epoch; recovery can atomically fence the old claimant and store a confirmed, normalized result. Ordinary replay never transfers ownership or redispatches a pending call. Legacy and fenced records cannot be claimed or completed through each other's APIs. Recovery requires a separate trusted operator permission and independently confirmed output; this is not a human identity provider, live SDK integration or distributed exactly-once execution.

Reproduce without model credentials or network calls:

```sh
python -m ai_lab.durable_recovery_demo
python -m unittest discover -s tests -p test_claimant_fencing.py -v
python -m unittest discover -s tests -p test_durable_recovery_demo.py -v
```

The synthetic scenario loses the upstream response, reopens SQLite, rejects another tenant, reconciles as an authorized operator and replays the redacted result. It observed one upstream invocation and a result count of two. Local validation and limitations are documented in the decision record; fresh current-head CI and maintainer review are required. No payment, production action or live model is involved.


### Trusted invocation-context resolver (review increment)

The durable lookup coordinator now exposes `lookup_from_context`, which obtains the authenticated session identity through an explicitly injected host/SDK resolver before entering journal claim or replay. A mismatch or missing/invalid resolver is denied before journal access and tool dispatch. The resolver is a trusted application dependency, not an authenticator: a vendor adapter must bind it to authenticated invocation metadata and never derive identity from tool arguments or user text. This is an offline integration seam; vendor SDK wiring, atomic grant revocation and deployment remain unverified.

Reproduce with `python -m unittest discover -s tests -p test_durable_lookup.py -v` or the full `python -m unittest discover -s tests -v` suite. Head `0035b7ec937c79505b5b81caab457190aaad043d` passed 70 tests plus the MCP client and coordinator commands, security scan and secret audit. See [exact-head regression](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/50824103423/job/156853979730), [security scan](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/50824103465/job/156853978760), [secret scan](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/50824103524/job/156853978313) and [PR #28](https://github.com/shai-ar/ai-engineering-research-lab/pull/28). These checks validate this component revision only; PR #28 remains draft with stacked-base reconciliation and maintainer review outstanding.
