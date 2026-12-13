# Offline pre-call authorization decision

AI-assisted synthetic research, 2026-12-13. Issue #6, authorization slice only.
Use a trusted application grant bound to tenant, agent and exact tool name before
dispatch. Denial is generic and precedes handler invocation. Alternatives:
vendor-native hooks alone (runtime-specific), or external policy service
(network and availability dependencies). This offline boundary is not a vendor
SDK adapter, argument-level authorization, durable approval, or production
security boundary. Registry and grant must be trusted and stable during dispatch.
No live model or paid API calls. Do not log arguments or grant contents.

Reproduce: `python -m unittest discover -s tests -p test_precall_authorization.py -v`.
Next: integrate with vendor hook contracts, Worker 3 normalization PR #11,
argument validation, and durable approval. Keep issue #6 open until integration
and CI evidence are verified.
