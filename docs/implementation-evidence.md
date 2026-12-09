# Implementation evidence and boundaries

Run python -m ai_lab.demo and python -m unittest discover -s tests -v from root.
The SQLite workflow demonstrates durable idempotency, tenant-filtered synthetic records, authorization before replay, parameterized SQL and bounded input count. The idempotency key identifies an investigation request, not a changing dataset snapshot; production should bind a source version. Tenant identity and permissions must originate from a trusted authentication layer. SQLite serializes writers; use a durable queue and partitioned database for distributed workers. No live model or MCP transport, no real financial mutation, no measured production throughput. Roles are validated metadata, not independently executing agents in this workflow.

## Design review checklist
- Authenticate identity at ingress; enforce scope on every tool.
- Validate schemas and payload sizes before ingestion.
- Use durable outbox and consumer deduplication for external events.
- Define SLOs, load tests and failure recovery before deployment.
- Keep secrets out of logs; audit access and define retention.
- Require human approval for high-impact actions.
