# SPEC-001: Revenue assurance agent team

## Problem
Billing operators need a read-only investigation of duplicate synthetic usage events.

## Requirements
- R1: Reject requests without a tenant, supported domain or nonempty query.
- R2: Allow only explicitly authorized specialist roles.
- R3: Reject more than four requested roles or duplicate roles.
- R4: Deny unknown tools and write operations.
- R5: Enforce a maximum query length of 1024 characters.
- R6: Return structured outcomes; never treat model text as authorization.

## Acceptance
Given a tenant with billing and security roles, a valid investigation is accepted. Given an unauthorized role, duplicated role, oversized query or mutation tool, reject before execution.

## Design
Trusted identity boundary -> contract validation -> policy -> hub -> specialist adapters -> structured result. Identity verification, live LLM integration, durable workflow and MCP adapters remain future work.

## Traceability
R1–R5: tests/test_contracts.py. R6: design requirement; execution boundary not yet integrated.

## Research
Compare deterministic routing against model-based routing using identical synthetic tasks. Measure success, policy violations, latency and cost. No measured results yet.
