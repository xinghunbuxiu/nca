# Implementation 08 — Evidence adjudication bridge

Status: IMPLEMENTED; deterministic policy-fixture tested. No production evaluator or adjudicator is connected.

## Purpose

The previous learning controller accepted `CriterionAssessment` rows directly from the action executor. That allowed a retrieval executor to both collect material and declare that it supports a learning criterion. This bridge separates those responsibilities.

`nca/learning_evidence_review.py` now:
1. Accepts criterion-scoped claim proposals and evidence candidates.
2. Validates evidence provenance and derivation relationships.
3. Calls the existing injected evidence evaluator for each evidence item.
4. Calls the existing injected claim adjudicator for each criterion.
5. Converts ACCEPTED / REJECTED / UNCERTAIN / NEEDS_MORE_EVIDENCE into SUPPORTS / CHALLENGES / PARTIAL.
6. Returns lineage groups for the learning-gap diagnosis. Derived evidence is grouped with its ancestors; distinct groups remain explicitly unproven independent.

## Trust boundary

The bridge does not make an evaluator or adjudicator trustworthy by naming it one. Their IDs, versions, calibration, independence, and performance must be separately qualified. Their decisions are attributed policy outputs, not truth certificates.

The bridge is not yet wired into `run_learning_decision_cycle`; this commit creates and tests the missing boundary before changing the controller contract. The next change must make action execution return evidence candidates only and require this review stage before any CriterionAssessment reaches diagnosis.

## Validation

Six deterministic tests cover verdict mapping, provenance grouping, duplicate evidence rejection, and missing lineage. No live model, external search, NOAA article, or real-world adjudicator is used.
