# Implementation 14 — Provider-neutral external action contract

Status: IMPLEMENTED; contract validation and deterministic archive/preflight tests added. No live provider adapter is connected.

This step defines a provider-neutral boundary for external learning actions:
- provider identity and version are pinned to each request and receipt;
- operation IDs and idempotency keys bind a retry/reconciliation identity;
- permission is checked before execution;
- maximum billable usage is checked against per-unit remaining budgets before execution;
- usage dimensions such as requests and USD_MICROS remain separate and are never summed across units;
- exact request bytes and raw response bytes can be archived as content-addressed objects;
- credential material must be injected out-of-band and the archived request must be explicitly reviewed as credential-free;
- receipts bind back to the original operation, idempotency key, provider version, and request digest;
- unknown outcomes require reconciliation and never authorize automatic retry;
- actual usage above the declared cap is surfaced as an overrun rather than discarded.

Limitations:
- This is a contract and local archive adapter, not a web-search or LLM provider implementation.
- The credential-free flag is a caller assertion, not a secret scanner.
- Provider capabilities are declarations that require provider-specific conformance tests before production trust.
- The controller does not yet call this protocol; multi-dimensional budget accounting and durable provider lifecycle events remain integration work.
- Raw response objects are archived, but source extraction, canonical URL normalization, duplicate-source lineage, and evidence review remain separate stages.
