# Coordinator release assessment: architecture and trust boundaries

The runnable coordinator evaluates synthetic quality, security and operations evidence. A unanimous pass requests human review; it never authorizes deployment.

```mermaid
flowchart TD
    E[Typed release evidence] --> C[Coordinator]
    C --> Q[Quality specialist]
    C --> S[Security specialist]
    C --> O[Operations specialist]
    Q --> G{All explicit passes?}
    S --> G
    O --> G
    G -->|No or error| B[Blocked]
    G -->|Yes| H[Human review required]
```

## Decision record

Use deterministic specialists for policy decisions rather than probabilistic model votes. A model may summarize evidence in a separate advisory layer, but cannot override the gate. The current example is sequential, local and synthetic; it does not authenticate evidence, deploy artifacts or implement durable audit storage.

## Reproduce

Run `python -m ai_lab.coordinator` and `python -m unittest discover -s tests -p test_coordinator.py -v` from the repository root.

[Implementation](../ai_lab/coordinator.py) · [Tests](../tests/test_coordinator.py) · [Verified regression run](https://github.com/shai-ar/ai-engineering-research-lab/actions/runs/48274038274)

Next: [tool interception](https://github.com/shai-ar/ai-engineering-research-lab/issues/6), [session lifecycle](https://github.com/shai-ar/ai-engineering-research-lab/issues/7), [handoffs](https://github.com/shai-ar/ai-engineering-research-lab/issues/8).
