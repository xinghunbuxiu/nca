# IMPLEMENTATION-17 — Durable multi-dimensional usage budget

Status: IMPLEMENTED; CI pending. No real provider integration or distributed atomicity.

The immutable `LearningUsageBudgetLedger` remains the pure projection. New
`PersistentLearningUsageBudget` persists configuration, reservations,
unknown outcomes and settlements as events in the same append-only ledger
used by provider lifecycle records. On open, it rebuilds and validates the
projection. A budget ID cannot be reopened with different limits.

Events: CONFIGURED, RESERVED, UNKNOWN and SETTLED, all under the
`LEARNING_USAGE_BUDGET_*` event family.

Required execution ordering: persist a reservation before invoking
`execute_provider_learning_action`; that function writes provider STARTED
before calling the provider. A crash between reservation and STARTED leaves
a held reservation without a recorded provider invocation. A crash after
STARTED leaves the provider outcome unresolved and the reservation held.
Unknown outcomes never release budget automatically.

The shared JSONL ledger is a local single-writer reference adapter. It does
not serialize concurrent writers and does not provide an atomic transaction
across storage and an external provider. This is not exactly-once execution.
Production needs a storage backend with an explicit locking/transaction
contract. The controller/provider executor integration and live search/LLM
providers remain unimplemented.
