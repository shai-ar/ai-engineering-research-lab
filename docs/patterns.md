# Twenty engineering approaches: selection and trade-offs

Curated for enterprise AI; not a statistical popularity ranking.

| Pattern | Real-world application | Trade-off / verification |
|---|---|---|
| Spec-driven development | Revenue assurance agent requirements and acceptance contracts | Specification drift; trace requirements to tests |
| Test-driven development | Authorization and tariff invariants | Tests do not prove complete security |
| Behavior-driven development | Booking cancellation acceptance scenarios | Maintain shared business vocabulary |
| Contract-first APIs | OpenAPI and MCP tool schemas | Compatibility checks and versioning |
| Domain-driven design | Billing, reservation and security bounded contexts | Context mapping and ownership |
| Hexagonal architecture | Swap LLM providers and tools via ports | Adapter contract tests |
| Modular monolith | Start product with explicit module boundaries | Avoid premature distribution |
| Microservices | Independent billing and security services | Network failures and operational cost |
| Event-driven architecture | Usage events and agent jobs | Duplicate delivery and schema evolution |
| CQRS | Separate booking commands and read projections | Eventual consistency |
| Event sourcing | Reconstruct billing history | Privacy, retention and replay complexity |
| Saga and transactional outbox | Coordinate reservation and payment | Compensation and idempotency |
| Hub-and-spoke | Central policy, domain agent teams | Hub bottleneck and blast radius |
| Supervisor and specialist agents | Research, billing, security delegation | Routing errors and evaluation |
| Durable workflow orchestration | Long-running human approval | Checkpointing and replay safety |
| RAG and grounded generation | Tenant-scoped enterprise knowledge | Retrieval quality and prompt injection |
| MCP and A2A interoperability | Tool access and agent delegation | Identity, protocol version and trust boundaries |
| Evaluation-driven development | Agent quality and security regression gates | Dataset bias and metric gaming |
| DevSecOps and policy as code | CI security checks and tool authorization | False positives and policy coverage |
| SRE and chaos engineering | Fault isolation, budgets and recovery | Controlled blast radius and measurable hypotheses |

## Implementation status
Executable spec validation and deterministic tool policy are included. Other patterns are architecture/research guidance until code and evidence are added.

## Research references
- https://github.com/github/spec-kit — specification-driven workflow
- https://modelcontextprotocol.io/specification/ — versioned MCP protocol
- https://a2a-protocol.org/ — agent interoperability
- https://owasp.org/www-project-top-10-for-large-language-model-applications/ — AI security
- https://sre.google/books/ — reliability engineering

References are starting points, not a verified latest-version audit.
