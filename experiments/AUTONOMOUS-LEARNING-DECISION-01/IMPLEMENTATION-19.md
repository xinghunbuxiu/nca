# IMPLEMENTATION-19 — Budget-gated provider executor

## Implemented boundary

`execute_budgeted_provider_learning_action` connects the durable multi-dimensional
budget adapter to the existing provider lifecycle adapter.

Order:
1. Validate permissions, provider capabilities, and current metric/unit balances.
2. Append the durable budget reservation.
3. Provider lifecycle appends STARTED.
4. Invoke the provider.
5. Validate the receipt and archived raw response.
6. Settle actual usage, or mark the reservation UNKNOWN.

The budget adapter and provider lifecycle writer must share the exact same
append-only ledger instance. A permission or preflight failure occurs before
reservation. A failure before STARTED releases the reservation through a
zero-usage settlement. Any uncertain outcome retains the full reservation.

## Boundaries

This adapter does not construct learning evidence candidates, adjudicate claims,
or call the learning decision controller. It does not provide distributed
locking, exactly-once semantics, provider authentication, or automatic recovery
of a SUCCEEDED provider operation whose budget settlement failed. Such a
reservation remains held for explicit reconciliation. No real provider is
included; tests use deterministic fixtures.
