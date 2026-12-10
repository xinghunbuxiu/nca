"""Separate factual action observations from independent usefulness assessment."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable

EXECUTION_STATUSES = {"SUCCEEDED", "PARTIAL", "FAILED"}
USEFULNESS_STATUSES = {"USEFUL", "NOT_USEFUL"}
NEXT_STEPS = {"ASSESS_EVIDENCE", "REPLAN", "HOLD_FOR_REVIEW"}

@dataclass(frozen=True)
class PlannedLearningAction:
    action_id: str
    expected_artifact_types: tuple[str, ...]
    planned_cost: int
    def validate(self) -> None:
        _required(self.action_id, "action_id")
        _unique_strings(self.expected_artifact_types, "expected_artifact_types", allow_empty=False)
        _nonnegative_integer(self.planned_cost, "planned_cost")

@dataclass(frozen=True)
class ObservedLearningAction:
    """Factual executor output; usefulness and reviewer assertions are forbidden."""
    action_id: str
    execution_status: str
    actual_artifact_types: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    actual_cost: int
    def validate(self) -> None:
        _required(self.action_id, "action_id")
        if self.execution_status not in EXECUTION_STATUSES:
            raise ValueError("unsupported execution_status")
        _unique_strings(self.actual_artifact_types, "actual_artifact_types", allow_empty=True)
        _unique_strings(self.evidence_ids, "evidence_ids", allow_empty=True)
        _nonnegative_integer(self.actual_cost, "actual_cost")

@dataclass(frozen=True)
class ActionOutcomeAssessment:
    usefulness: str
    rationale: str
    reviewer_id: str
    reviewer_version: str
    policy_id: str
    policy_version: str
    def validate(self) -> None:
        if self.usefulness not in USEFULNESS_STATUSES:
            raise ValueError("unsupported usefulness")
        for field in ("rationale", "reviewer_id", "reviewer_version", "policy_id", "policy_version"):
            _required(getattr(self, field), field)

@dataclass(frozen=True)
class LearningActionReview:
    action_id: str
    findings: tuple[str, ...]
    missing_artifact_types: tuple[str, ...]
    unexpected_artifact_types: tuple[str, ...]
    cost_delta: int
    next_step: str
    evidence_ids: tuple[str, ...]
    assessment: ActionOutcomeAssessment | None
    reviewer_qualified: bool
    gap_solved: bool = False

def review_learning_action(planned: PlannedLearningAction, observed: ObservedLearningAction,
                           assessment: ActionOutcomeAssessment | None, *,
                           reviewer_qualified: bool) -> LearningActionReview:
    planned.validate()
    observed.validate()
    if planned.action_id != observed.action_id:
        raise ValueError("planned and observed action IDs must match")
    if assessment is not None:
        assessment.validate()
    expected, actual = set(planned.expected_artifact_types), set(observed.actual_artifact_types)
    missing, unexpected = tuple(sorted(expected-actual)), tuple(sorted(actual-expected))
    delta, findings = observed.actual_cost-planned.planned_cost, []
    if observed.execution_status == "FAILED": findings.append("EXECUTION_FAILED")
    elif observed.execution_status == "PARTIAL": findings.append("EXECUTION_PARTIAL")
    if missing: findings.append("EXPECTED_OUTPUT_MISSING")
    if unexpected: findings.append("UNEXPECTED_OUTPUT_OBSERVED")
    if delta > 0: findings.append("COST_OVERRUN")
    if assessment is None: findings.append("OUTPUT_USEFULNESS_UNASSESSED")
    elif not reviewer_qualified: findings.append("ACTION_REVIEWER_NOT_QUALIFIED")
    elif assessment.usefulness == "NOT_USEFUL": findings.append("OUTPUT_ASSESSED_NOT_USEFUL")
    elif not missing and observed.execution_status == "SUCCEEDED":
        findings.append("EXPECTED_OUTPUTS_OBSERVED")
    if observed.execution_status == "FAILED" or missing: next_step = "REPLAN"
    elif assessment is None or not reviewer_qualified: next_step = "HOLD_FOR_REVIEW"
    elif assessment.usefulness == "NOT_USEFUL": next_step = "REPLAN"
    else: next_step = "ASSESS_EVIDENCE"
    return LearningActionReview(planned.action_id, tuple(findings), missing, unexpected,
                                delta, next_step, observed.evidence_ids, assessment,
                                reviewer_qualified, False)

def _required(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")

def _unique_strings(values: Iterable[str], field: str, *, allow_empty: bool) -> None:
    if not isinstance(values, tuple): raise ValueError(f"{field} must be a tuple")
    if not allow_empty and not values: raise ValueError(f"{field} must not be empty")
    if any(not isinstance(v, str) or not v.strip() for v in values):
        raise ValueError(f"{field} must contain non-empty strings")
    if len(set(values)) != len(values): raise ValueError(f"{field} must not contain duplicates")

def _nonnegative_integer(value: int, field: str) -> None:
    if type(value) is not int or value < 0:
        raise ValueError(f"{field} must be a non-negative integer")
