# Agent workflow control primitives

Five offline examples: tool allowlisting, strict evidence normalization, scoped handoff with depth limit, scalar context snapshot projection, and integer budget reservation. Run python -m unittest discover -s tests -p test_industry_controls.py -v.

These are framework-neutral building blocks, not actual SDK hooks or a persistent session manager. Identity and allowed scopes must come from trusted runtime configuration. Snapshot projection is not a full session fork. Budget arithmetic is not atomic across workers. No live model or external tools are invoked. SDK integration and durable state remain open in issues #6–8.
