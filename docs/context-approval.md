# Context-bound durable human approval — 2026-12-10

AI-assisted reference experiment and concurrency follow-up; no live model, real human approval, or deployment is claimed.

## Decision
Treat model proposals and MCP annotations as untrusted. Bind a host-approved synthetic release request to tenant, exact artifact digest, operation version and sandbox environment. Persist the approval and consume it in the same SQLite transaction as an internal queue insertion. This extends the existing in-memory controls and checkpoint examples with durable single-use authorization, not a replacement for them.

Flow: agent proposal → host validation → pending approval → authenticated human review (simulated here) → atomic consume + queue → external executor (not implemented).

## Enterprise integration
CI/CD: use immutable artifact digests and a separate deployment identity; queue insertion is not deployment. API: derive tenant and reviewer from verified identity, never request JSON; expose request, approve and enqueue endpoints with explicit scopes. Data: store approvals and outbox together; retention and encryption are deployment concerns. Security: deny altered artifact, wrong tenant, expired or reused approval; use trusted clock and enforce reviewer separation upstream. Observability: emit bounded decision counters and correlation IDs without credentials or raw prompts. Human approval: show exact artifact and target before confirmation; demo reviewer is synthetic.

## Alternatives and limits
PostgreSQL conditional updates and transactional outbox support multi-worker deployments; Temporal can persist workflow state but does not replace authorization. Signed capabilities can cross trust boundaries but need replay protection. SQLite is a local baseline. No authenticated HTTP, MCP transport integration, real reviewer identity, revocation, external executor, audit export or production concurrency benchmark. Clock and tenant are trusted host inputs. Queue stores digest only, so an external executor would need an immutable artifact registry mapping.

## Reproduce
From repository root: `python -m ai_lab.context_approval` and `python -m unittest discover -s tests -p test_context_approval.py -v`.

## Primary sources
- [MCP 2026-07-28 tool specification](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/server/tools.mdx): validate tool inputs/results and treat annotations as untrusted.
- [MCP maintainers, Tool Annotations as Risk Vocabulary, 2026-03-16](https://blog.modelcontextprotocol.io/posts/2026-03-16-tool-annotations/): distinguish hints from enforcement.
- [NSA MCP security design considerations, 2026](https://media.defense.gov/2026/Jun/02/2003943289/-1/-1/0/CSI_MCP_SECURITY.PDF): context binding and chained output validation.

## Concurrent consumption regression — 2026-12-11

Two independent SQLite connections race to consume the same approval, synchronized by a bounded barrier. The expected invariant is exactly one successful enqueue and one durable queue row. This is a local correctness test, not a throughput or distributed concurrency benchmark. See PR #10 CI for actual execution evidence. SQLite serializes writers; see [SQLite isolation](https://www.sqlite.org/isolation.html).
