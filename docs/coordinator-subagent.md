# Coordinator–subagent release assessment

AI-assisted reference experiment, 2026-12-09. Run from repository root:
```bash
python -m ai_lab.coordinator
python -m unittest discover -s tests -p test_coordinator.py -v
```
The coordinator dispatches immutable synthetic evidence to quality, security and operations specialists in fixed order. Only explicit boolean success counts; missing workers and exceptions block the recommendation. Even unanimous success requests human review, never deployment.

## Enterprise integration
Use authenticated CI evidence bound to an artifact digest, verified scanner attestations, and a rollback readiness check. Expose a read-only assessment API; send structured decisions to a protected deployment environment with independent approval. Correlate trace IDs and record policy version, evidence provenance and latency. Do not feed untrusted model text into shell commands.

## Trade-offs
Fixed sequential dispatch is reproducible and cheap; parallel or model-driven delegation can improve flexibility but needs bounded execution, isolation, budgets and schema validation. This implementation uses deterministic functions, not live LLM agents. Evidence authenticity, timeouts, durable audit storage and production deployment are not implemented. No external actions or credentials are used.

Reference: https://www.anthropic.com/research/building-effective-agents (orchestrator-workers pattern).
