# IMPLEMENTATION-20 — Provider action executor bridge

## Implemented boundary

build_budgeted_provider_action_executor adapts the durable provider executor
to the LearningActionExecution contract consumed by run_learning_decision_cycle.

The following responsibilities remain injected:
- request construction from a selected action and its generated questions;
- provider invocation;
- extraction of artifact types and raw evidence candidates from the archived
  provider response;
- projection of provider receipt cost into the controller's scalar cost unit.

The bridge validates candidate IDs and criterion scope, maps provider failure
to a failed factual observation, and does not accept or create evidence
assessments, lineage assessments, or claim verdicts. Those remain the separate
controller evidence-review stage.

## Cost separation

Provider resource usage remains a multidimensional metric/unit budget
(reserved, settled, or UNKNOWN). The controller's scalar actual_cost is
computed only by the explicitly injected cost projector in the controller's
declared budget_unit. The bridge never adds tokens, requests, or other provider
usage quantities into that scalar value.

## Recovery and limits

The provider budget and lifecycle writer must share the same append-only
ledger instance. UNKNOWN outcomes raise and do not become controller
observations. The existing provider adapter retains reservations for uncertain
outcomes and never automatically replays them.

This is an executable adapter contract with deterministic tests. It is not a
real search provider, does not parse arbitrary web pages, and does not establish
that extracted candidate evidence is true or independent. Production request
builders, provider adapters, artifact extractors, reviewer qualification, and
a real end-to-end controller run remain unimplemented.
