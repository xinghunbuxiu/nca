# IMPLEMENTATION-18 — Restore declared test dependencies in CI

The NCA unit-test suite imports `jsonschema` in capability-contract,
execution-trace and knowledge-schema tests. The CI workflow previously
installed only the optional Ed25519 dependency, so the full test discovery
failed at import time with three `ModuleNotFoundError: jsonschema` errors.

Add `requirements-test.txt` and install it alongside the existing signature
requirements before test discovery. This fixes the environment contract;
it does not change runtime dependencies or weaken/skip tests.

Validation: CI rerun is required.