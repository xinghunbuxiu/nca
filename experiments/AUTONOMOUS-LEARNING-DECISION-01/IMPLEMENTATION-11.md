# Implementation 11 — Unified learning cost accounting

Status: IMPLEMENTED; deterministic unit and integrated cycle tests added.

All costs in one learning cycle use one explicitly declared unit. Each cost entry records a unique operation ID, stage, integer amount, unit, provider identity, and provider version. The controller now accounts for action execution, independent action-outcome review, and evidence evaluation plus claim adjudication. Budget is checked after each stage; if review cost exceeds the budget, evidence is not applied to the learner's gap state. The report preserves cost entries.

Limitations: costs are caller-reported integer units, not independently metered billing facts. The evaluator and adjudicator are currently grouped in one costed stage. Cost entries are not yet persisted to the append-only event ledger, so process-crash recovery is not claimed. The next step is to persist these cost entries and cycle decisions as append-only events before connecting live search and model adapters.
