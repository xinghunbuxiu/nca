# Implementation 13 — Write-ahead decision events and recovery classification

Status: IMPLEMENTED; deterministic writer, recovery-classification, and cycle integration tests added.

The learning decision controller now accepts an optional synchronous event sink. With LearningDecisionEventWriter, each decision event is appended to the existing hash-chained JSONL ledger before the controller proceeds. ACTION_EXECUTION_STARTED is durable before the executor is called, and ACTION_EXECUTION_OBSERVED is durable immediately after a valid observation is returned and before independent review begins.

Recovery inspection classifies interrupted work as OUTCOME_UNKNOWN_REQUIRES_RECONCILIATION, ACTION_REVIEW_PENDING, EVIDENCE_REVIEW_PENDING, or ACTION_REVIEWED_NO_PENDING_EVIDENCE. It never authorizes automatic replay. A fresh writer refuses to reuse a session that already has write-ahead events.

Limitations: this is not full automatic resume. Unknown external operations require provider/human reconciliation to avoid duplicate side effects. Events contain decision details and execution metadata, not durable provider-specific request/response bodies or raw artifact archives. The ledger remains a single-writer local reference adapter, not a distributed transaction coordinator. A crash after an external side effect but before ACTION_EXECUTION_OBSERVED remains ambiguous by design.
