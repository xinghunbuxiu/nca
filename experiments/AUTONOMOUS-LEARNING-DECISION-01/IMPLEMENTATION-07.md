# AUTONOMOUS-LEARNING-DECISION-01 — Implementation 07

Status: IMPLEMENTED (structured orchestration only); MOCK-EXECUTOR-TESTED; no real web or LLM executor is connected.

## What changed

`nca/learning_decision_cycle.py` connects the existing structured stages:

1. Diagnose declared success criteria against supplied assessments and provenance roots.
2. Generate questions only for currently open gaps.
3. Select one permitted action within the remaining budget.
4. Pass the selected action and its gap-specific questions to an injected executor.
5. Compare observed outputs, evidence references, usefulness review, and actual cost with the plan.
6. Only after an action is reviewed as suitable for evidence assessment, append its assessments and lineage and diagnose the gaps again.
7. Replan against the changed diagnosis rather than executing a stale multi-action plan.

An action executor must return the observed action, criterion assessments, and evidence lineage. Evidence IDs must match exactly; assessments may only refer to gaps covered by that action and evidence returned by it.

## Safety and epistemic boundaries

- Search, model consultation, experiments, and internal retrieval remain injected action executors; this module does not browse or call a model.
- The question generator still receives structured targets. It does not infer search intent from free text.
- The assessment records are supplied by an external evaluator/reviewer. The controller does not decide truth.
- Unassessed or not-useful outputs do not update the diagnosis.
- Actual cost overruns are recorded and stop the cycle.
- The report is an in-memory trace. It is not yet persisted to the NCA knowledge archive or distributed event store.
- `automatic_knowledge_acceptance` remains false. A criterion marked SUPPORTED is only as reliable as the supplied assessment and evidence-lineage review.

## Validation

The focused tests use an injected deterministic mock executor to cover the complete stage sequence, permission denial, unassessed output, not-useful output, assessment scope violations, evidence-lineage mismatch, cost overrun, and already-satisfied tasks.

This is not an end-to-end NOAA article learning result. No NOAA article has been ingested by this controller, and no production search/LLM backend has been connected.

## Remaining work

1. Implement real, permission-bounded action executors for internal retrieval, web search, model consultation, and experiments.
2. Evaluate source reliability, source dependence, claim support, and scope before creating criterion assessments.
3. Persist the complete event trace and artifacts in the append-only knowledge archive.
4. Compare this integrated controller against fixed-search and direct-answer baselines on held-out tasks, including transfer and cost.
5. Only then test whether the controller discovers missing criteria from natural-language objectives; do not smuggle evaluation criteria into the learner's initial input.
