# Implementation 16 — Multi-dimensional usage budget ledger

Status: IMPLEMENTED; immutable reservation/settlement ledger and deterministic tests. Not yet connected to the decision-cycle controller.

Usage is accounted by the pair (metric, unit), not by unit alone. This matters because two quantities can share a nominal unit while representing different resource dimensions, such as request count and token count.

The ledger supports:
- explicit per-metric/per-unit limits;
- reservation of maximum billable usage before an external action;
- retaining the full reservation when an outcome becomes UNKNOWN;
- settlement to actual usage after a known outcome, releasing unused reservation;
- preserving over-budget actual usage rather than clipping it;
- rejecting duplicate operation IDs and repeated settlement.

The provider preflight contract now checks the same (metric, unit) pair and returns a structured list of maximum usage dimensions.

Limitations:
- This is an immutable in-memory ledger, not yet durable or wired into the controller/provider lifecycle.
- Callers must persist the resulting ledger state alongside lifecycle events before treating the reservation as operationally durable.
- The current provider lifecycle adapter does not yet reserve/settle this ledger automatically.
