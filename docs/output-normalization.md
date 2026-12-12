# Offline output normalization (issue #6)

AI-assisted independent synthetic experiment. Input is a JSON string of at most 16,384 characters, with required status (ok or not_found) and integer count (0–10,000). not_found requires zero count. Optional string token/email fields are dropped; unknown fields, duplicates and malformed types are rejected with a generic error. Only status and count cross the boundary. This deliberately narrow schema is a proposed synthetic lookup contract, not a generic SDK result schema. It does not authenticate data, authorize tools, redact upstream logs or verify live SDK integration. The specialist retains authorization and integration ownership.

Run from repository root: `python -m unittest discover -s tests -p test_output_normalization.py -v`. No external dependencies or credentials. Isolated rerun on 2026-12-12: 5 tests in 0.003s, OK (16 invalid-input subcases). Full repository CI and maintainer review pending.
