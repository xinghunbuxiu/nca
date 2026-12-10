# Implementation 15 — Provider action lifecycle and reconciliation

Status: IMPLEMENTED; local append-only lifecycle adapter and deterministic tests. No live provider is connected.

The lifecycle adapter writes STARTED before invoking a provider. It records a terminal receipt only after the receipt is validated and, for success, the raw response digest is verified against the content-addressed archive. Exceptions after invocation are conservatively recorded as UNKNOWN where possible. A remaining STARTED event is also classified as requiring reconciliation.

Unknown operations cannot be replayed. Explicit reconciliation records an externally confirmed provider outcome, idempotency key, provider request ID and reconciliation reference. The operator/reference fields are assertions; this adapter does not authenticate the actor or verify the external provider console.

Limitations:
- The append-only ledger is local and single-writer, not a distributed transaction coordinator.
- A crash between provider side effect and local terminal-event append leaves STARTED and requires reconciliation.
- Reconciliation does not itself create or import a trusted evidence artifact.
- The lifecycle adapter is not yet wired into the decision-cycle controller or a live search/LLM provider.
- Provider adapter must archive raw request/response bytes and keep credentials out of the request/event payload.
