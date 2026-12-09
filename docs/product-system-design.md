# AI-native product and system design playbook

## Case study: multi-tenant revenue assurance platform
Operators investigate duplicate usage events and reconcile billing discrepancies. MVP is read-only investigation with auditable evidence; no autonomous financial adjustments. Target assumptions (not measurements): 100 tenants, 100 events/s average, 1000 peak, 1 KB/event = 8.64 GB/day raw at average. Thirty-day raw retention ~259 GB before replication and indexing. Target API p95 300 ms for cached reads; agent jobs asynchronous. Define availability and recovery objectives with stakeholders.

## Architecture
API gateway -> authenticated tenant context -> command service -> transactional database/outbox -> queue -> idempotent workers -> read projections. Agent hub consumes scoped read tools via MCP adapter; specialist spokes return evidence; policy gate validates outputs. Human approval for mutations. Start modular monolith; extract services only on measured scaling or ownership needs.

## Pattern catalog
| Pattern | Application | Validation |
|---|---|---|
| Product discovery | operator interviews | outcome metric |
| Jobs to be done | reconcile discrepancy | acceptance scenario |
| SDD | requirements IDs | traceability |
| TDD / BDD | tariff invariants | regression |
| DDD | billing bounded context | context map |
| C4 | context/container diagrams | boundary review |
| ADR | database selection | alternatives |
| OpenAPI | investigation endpoint | contract test |
| AsyncAPI | usage events | schema compatibility |
| Hexagonal | provider adapters | adapter tests |
| Modular monolith | initial deployment | dependency checks |
| Microservices | independent workers | load test |
| CQRS | read projection | lag metric |
| Event sourcing | immutable charge history | replay |
| Outbox | reliable publication | crash test |
| Saga | compensation | failure injection |
| Idempotency | duplicate delivery | replay test |
| Cache aside | lookup latency | invalidation test |
| Rate limiting | tenant quota | burst test |
| Bulkhead | isolate workloads | saturation test |
| Circuit breaker | downstream outage | recovery test |
| Backpressure | queue overload | bounded memory |
| Sharding | tenant partition | skew analysis |
| CDC | warehouse ingestion | offset recovery |
| Lakehouse | historical analysis | schema evolution |
| Data lineage | evidence provenance | audit |
| Hub/spoke | domain specialists | routing eval |
| Supervisor | delegate research | task success |
| MCP | scoped tools | protocol conformance |
| A2A | remote agent delegation | identity checks |
| RAG | evidence retrieval | groundedness |
| Human approval | high-impact action | replay denial |
| Eval-driven development | model changes | golden dataset |
| Context engineering | bounded context | token metrics |
| Worktrees | parallel coding | merge review |
| Policy as code | tool authorization | negative tests |
| DevSecOps | CI gates | scan evidence |
| SLO/error budget | service health | burn rate |
| Chaos engineering | worker outage | recovery |
| Canary rollout | controlled release | rollback drill |

## Claude Code workflow
Use root CLAUDE.md for constraints, .claude/agents for specialist reviews, .claude/skills for repeatable workflows, and shared settings for permissions. Inspect all repository instructions before trusting them. Start in plan mode, invoke /product-design, approve plan, implement in isolated branches/worktrees, run tests, review diffs and obtain human approval. Hooks and MCP connections require separate review; no external server enabled by default. Settings are not a security sandbox.

References: https://code.claude.com/docs/en/overview ; https://code.claude.com/docs/en/settings ; https://code.claude.com/docs/en/how-claude-code-works

Status: design playbook and configuration examples; Claude Code execution and production targets not verified.
