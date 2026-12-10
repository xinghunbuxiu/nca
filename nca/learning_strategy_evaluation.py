"""Paired evaluation of learning strategies across the same held-out tasks.

This module reports descriptive evidence for review. It does not establish
causality, mutate the active policy, or promote a strategy automatically.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from statistics import fmean
from typing import Iterable

RECOMMENDATIONS = {
    "INSUFFICIENT_EVIDENCE",
    "CANDIDATE_FOR_REVIEW",
    "RETAIN_BASELINE",
    "MIXED_RESULT",
}


@dataclass(frozen=True)
class StrategyTaskOutcome:
    strategy_id: str
    task_id: str
    direct_score: float
    transfer_score: float
    cost: int

    def validate(self) -> None:
        _required(self.strategy_id, "strategy_id")
        _required(self.task_id, "task_id")
        for field in ("direct_score", "transfer_score"):
            value = getattr(self, field)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{field} must be numeric")
            if not isfinite(value) or not 0 <= value <= 1:
                raise ValueError(f"{field} must be finite and between 0 and 1")
        if type(self.cost) is not int or self.cost < 0:
            raise ValueError("cost must be a non-negative integer")


@dataclass(frozen=True)
class StrategyEvaluationCriteria:
    minimum_paired_tasks: int
    minimum_mean_direct_gain: float
    minimum_mean_transfer_gain: float
    maximum_mean_cost_increase: float

    def validate(self) -> None:
        if type(self.minimum_paired_tasks) is not int or self.minimum_paired_tasks < 1:
            raise ValueError("minimum_paired_tasks must be a positive integer")
        for field in (
            "minimum_mean_direct_gain",
            "minimum_mean_transfer_gain",
            "maximum_mean_cost_increase",
        ):
            value = getattr(self, field)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{field} must be numeric")
            if not isfinite(value):
                raise ValueError(f"{field} must be finite")


@dataclass(frozen=True)
class PairedTaskDelta:
    task_id: str
    direct_gain: float
    transfer_gain: float
    cost_delta: int


@dataclass(frozen=True)
class StrategyEvaluation:
    baseline_strategy_id: str
    candidate_strategy_id: str
    paired_task_count: int
    mean_direct_gain: float | None
    mean_transfer_gain: float | None
    mean_cost_delta: float | None
    candidate_direct_wins: int
    candidate_transfer_wins: int
    candidate_cost_savings: int
    paired_deltas: tuple[PairedTaskDelta, ...]
    recommendation: str
    rationale: tuple[str, ...]
    automatic_promotion: bool = False


def evaluate_strategy_pair(
    *,
    baseline_strategy_id: str,
    candidate_strategy_id: str,
    outcomes: Iterable[StrategyTaskOutcome],
    criteria: StrategyEvaluationCriteria,
) -> StrategyEvaluation:
    """Compare two strategy versions on exactly matched task IDs."""
    _required(baseline_strategy_id, "baseline_strategy_id")
    _required(candidate_strategy_id, "candidate_strategy_id")
    if baseline_strategy_id == candidate_strategy_id:
        raise ValueError("baseline and candidate strategy IDs must differ")
    criteria.validate()

    rows = tuple(outcomes)
    indexed: dict[tuple[str, str], StrategyTaskOutcome] = {}
    for row in rows:
        row.validate()
        if row.strategy_id not in {baseline_strategy_id, candidate_strategy_id}:
            raise ValueError("outcome contains an unrelated strategy")
        key = (row.strategy_id, row.task_id)
        if key in indexed:
            raise ValueError("duplicate outcome for strategy and task")
        indexed[key] = row

    baseline = {task for strategy, task in indexed if strategy == baseline_strategy_id}
    candidate = {task for strategy, task in indexed if strategy == candidate_strategy_id}
    if baseline != candidate:
        raise ValueError("baseline and candidate must cover exactly the same task IDs")

    deltas = tuple(
        PairedTaskDelta(
            task_id=task_id,
            direct_gain=indexed[(candidate_strategy_id, task_id)].direct_score
                        - indexed[(baseline_strategy_id, task_id)].direct_score,
            transfer_gain=indexed[(candidate_strategy_id, task_id)].transfer_score
                          - indexed[(baseline_strategy_id, task_id)].transfer_score,
            cost_delta=indexed[(candidate_strategy_id, task_id)].cost
                       - indexed[(baseline_strategy_id, task_id)].cost,
        )
        for task_id in sorted(baseline)
    )
    count = len(deltas)
    direct = fmean(item.direct_gain for item in deltas) if deltas else None
    transfer = fmean(item.transfer_gain for item in deltas) if deltas else None
    cost = fmean(item.cost_delta for item in deltas) if deltas else None
    rationale: list[str] = []

    if count < criteria.minimum_paired_tasks:
        recommendation = "INSUFFICIENT_EVIDENCE"
        rationale.append("PAIRED_TASK_COUNT_BELOW_REQUIRED_MINIMUM")
    else:
        direct_ok = direct >= criteria.minimum_mean_direct_gain
        transfer_ok = transfer >= criteria.minimum_mean_transfer_gain
        cost_ok = cost <= criteria.maximum_mean_cost_increase
        if direct_ok and transfer_ok and cost_ok:
            recommendation = "CANDIDATE_FOR_REVIEW"
            rationale.append("ALL_DECLARED_COMPARISON_CRITERIA_MET")
        elif direct < criteria.minimum_mean_direct_gain and transfer < criteria.minimum_mean_transfer_gain:
            recommendation = "RETAIN_BASELINE"
            rationale.append("DIRECT_AND_TRANSFER_GAINS_BELOW_THRESHOLDS")
        else:
            recommendation = "MIXED_RESULT"
            if not direct_ok:
                rationale.append("DIRECT_GAIN_BELOW_THRESHOLD")
            if not transfer_ok:
                rationale.append("TRANSFER_GAIN_BELOW_THRESHOLD")
            if not cost_ok:
                rationale.append("COST_INCREASE_ABOVE_THRESHOLD")

    return StrategyEvaluation(
        baseline_strategy_id=baseline_strategy_id,
        candidate_strategy_id=candidate_strategy_id,
        paired_task_count=count,
        mean_direct_gain=direct,
        mean_transfer_gain=transfer,
        mean_cost_delta=cost,
        candidate_direct_wins=sum(item.direct_gain > 0 for item in deltas),
        candidate_transfer_wins=sum(item.transfer_gain > 0 for item in deltas),
        candidate_cost_savings=sum(item.cost_delta < 0 for item in deltas),
        paired_deltas=deltas,
        recommendation=recommendation,
        rationale=tuple(rationale),
        automatic_promotion=False,
    )


def _required(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
