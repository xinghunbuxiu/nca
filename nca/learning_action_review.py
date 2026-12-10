"""Review planned learning actions against observed outcomes.

This module detects observable plan/result mismatches. It does not infer semantic
root causes, validate evidence truth, or mark a learning gap as solved.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

EXECUTION_STATUSES = {"SUCCEEDED", "PARTIAL", "FAILED"}
USEFULNESS_STATUSES = {"USEFUL", "NOT_USEFUL", "UNASSESSED"}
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
    action_id: str
    execution_status: str
    actual_artifact_types: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    actual_cost: int
    usefulness: str
    reviewer_id: str = ""
    assessment_basis: str = ""

    def validate(self) -> None:
        _required(self.action_id, "action_id")
        if self.execution_status not in EXECUTION_STATUSES:
            raise ValueError("unsupported execution_status")
        _unique_strings(self.actual_artifact_types, "actual_artifact_types", allow_empty=True)
        _unique_strings(self.evidence_ids, "evidence_ids", allow_empty=True)
        _nonnegative_integer(self.actual_cost, "actual_cost")
        if self.usefulness not in USEFULNESS_STATUSES:
            raise ValueError("unsupported usefulness")
        if self.usefulness == "UNASSESSED":
            if self.reviewer_id or self.assessment_basis:
                raise ValueError("unassessed outcome cannot carry reviewer assessment")
        else:
            _required(self.reviewer_id, "reviewer_id")
            _required(self.assessment_basis, "assessment_basis")
            if self.usefulness == "USEFUL" and not self.evidence_ids:
                raise ValueError("useful outcome requires evidence references")


@dataclass(frozen=True)
class LearningActionReview:
    action_id: str
    findings: tuple[str, ...]
    missing_artifact_types: tuple[str, ...]
    unexpected_artifact_types: tuple[str, ...]
    cost_delta: int
    next_step: str
    evidence_ids: tuple[str, ...]
    gap_solved: bool = False


def review_learning_action(
    planned: PlannedLearningAction,
    observed: ObservedLearningAction,
) -> LearningActionReview:
    """Compare one action's declared expectations with its recorded outcome."""
    planned.validate()
    observed.validate()
    if planned.action_id != observed.action_id:
        raise ValueError("planned and observed action IDs must match")

    expected = set(planned.expected_artifact_types)
    actual = set(observed.actual_artifact_types)
    missing = tuple(sorted(expected - actual))
    unexpected = tuple(sorted(actual - expected))
    cost_delta = observed.actual_cost - planned.planned_cost
    findings = []

    if observed.execution_status == "FAILED":
        findings.append("EXECUTION_FAILED")
    elif observed.execution_status == "PARTIAL":
        findings.append("EXECUTION_PARTIAL")

    if missing:
        findings.append("EXPECTED_OUTPUT_MISSING")
    if unexpected:
        findings.append("UNEXPECTED_OUTPUT_OBSERVED")
    if cost_delta > 0:
        findings.append("COST_OVERRUN")
    if observed.usefulness == "NOT_USEFUL":
        findings.append("OUTPUT_ASSESSED_NOT_USEFUL")
    elif observed.usefulness == "UNASSESSED":
        findings.append("OUTPUT_USEFULNESS_UNASSESSED")
    elif not missing and observed.execution_status == "SUCCEEDED":
        findings.append("EXPECTED_OUTPUTS_OBSERVED")

    if observed.execution_status == "FAILED" or missing or observed.usefulness == "NOT_USEFUL":
        next_step = "REPLAN"
    elif observed.usefulness == "UNASSESSED":
        next_step = "HOLD_FOR_REVIEW"
    else:
        next_step = "ASSESS_EVIDENCE"

    return LearningActionReview(
        action_id=planned.action_id,
        findings=tuple(findings),
        missing_artifact_types=missing,
        unexpected_artifact_types=unexpected,
        cost_delta=cost_delta,
        next_step=next_step,
        evidence_ids=observed.evidence_ids,
        gap_solved=False,
    )


def _required(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


def _unique_strings(values: Iterable[str], field: str, *, allow_empty: bool) -> None:
    if not isinstance(values, tuple):
        raise ValueError(f"{field} must be a tuple")
    if not allow_empty and not values:
        raise ValueError(f"{field} must not be empty")
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError(f"{field} must contain non-empty strings")
    if len(set(values)) != len(values):
        raise ValueError(f"{field} must not contain duplicates")


def _nonnegative_integer(value: int, field: str) -> None:
    if type(value) is not int or value < 0:
        raise ValueError(f"{field} must be a non-negative integer")
