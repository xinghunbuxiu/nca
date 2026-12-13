"""External evaluation of delayed recall; ground truth never enters individual memory."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Iterable


class RecallItemStatus(str, Enum):
    CORRECT = "CORRECT"
    OMISSION = "OMISSION"
    FALSE_RECALL = "FALSE_RECALL"


@dataclass(frozen=True)
class ExperimentGroundTruth:
    """Experimenter-only stimulus record, kept outside the individual's ledger."""
    trial_id: str
    stimulus_signal_ids: tuple[str, ...]
    target_signal_ids: tuple[str, ...]
    presentation_tick: int

    def __post_init__(self) -> None:
        if not isinstance(self.trial_id, str) or not self.trial_id.strip():
            raise ValueError("trial_id must be non-empty")
        for name, values in (
            ("stimulus_signal_ids", self.stimulus_signal_ids),
            ("target_signal_ids", self.target_signal_ids),
        ):
            if not isinstance(values, tuple):
                raise TypeError(f"{name} must be a tuple")
            if any(not isinstance(value, str) or not value.strip() for value in values):
                raise ValueError(f"{name} must contain non-empty strings")
            if len(values) != len(set(values)):
                raise ValueError(f"{name} must contain unique IDs")
        if not set(self.target_signal_ids).issubset(self.stimulus_signal_ids):
            raise ValueError("target IDs must be part of the presented stimulus")
        if (not isinstance(self.presentation_tick, int)
                or isinstance(self.presentation_tick, bool)
                or self.presentation_tick < 0):
            raise ValueError("presentation_tick must be a non-negative integer")


@dataclass(frozen=True)
class RecallItemResult:
    signal_id: str
    status: RecallItemStatus


@dataclass(frozen=True)
class RecallEvaluation:
    trial_id: str
    presentation_tick: int
    recall_tick: int
    target_count: int
    recalled_count: int
    correct_count: int
    omission_count: int
    false_recall_count: int
    item_results: tuple[RecallItemResult, ...]

    @property
    def target_recall_rate(self) -> float:
        return self.correct_count / self.target_count if self.target_count else 0.0

    @property
    def recall_precision(self) -> float:
        return self.correct_count / self.recalled_count if self.recalled_count else 0.0


def evaluate_delayed_recall(
    ground_truth: ExperimentGroundTruth,
    recalled_signal_ids: Iterable[str],
    *,
    recall_tick: int,
) -> RecallEvaluation:
    """Compare a submitted recall only after it is produced by the individual.

    This evaluator is an experiment-side observer. It must not be passed to
    attention, encoding, retrieval, or any other individual-facing interface.
    """
    if not isinstance(ground_truth, ExperimentGroundTruth):
        raise TypeError("ground_truth must be an ExperimentGroundTruth")
    if (not isinstance(recall_tick, int) or isinstance(recall_tick, bool)
            or recall_tick < ground_truth.presentation_tick):
        raise ValueError("recall_tick must be an integer at or after presentation")
    if isinstance(recalled_signal_ids, (str, bytes)):
        raise TypeError("recalled_signal_ids must be an iterable of IDs, not a string")
    recalled = tuple(recalled_signal_ids)
    if any(not isinstance(value, str) or not value.strip() for value in recalled):
        raise ValueError("recalled IDs must be non-empty strings")
    if len(recalled) != len(set(recalled)):
        raise ValueError("recalled IDs must be unique")

    targets = set(ground_truth.target_signal_ids)
    recalled_set = set(recalled)
    results = [
        RecallItemResult(signal_id, RecallItemStatus.CORRECT if signal_id in recalled_set
                         else RecallItemStatus.OMISSION)
        for signal_id in ground_truth.target_signal_ids
    ]
    results.extend(
        RecallItemResult(signal_id, RecallItemStatus.FALSE_RECALL)
        for signal_id in recalled if signal_id not in targets
    )
    correct = sum(item.status is RecallItemStatus.CORRECT for item in results)
    omissions = sum(item.status is RecallItemStatus.OMISSION for item in results)
    false_recalls = sum(item.status is RecallItemStatus.FALSE_RECALL for item in results)
    return RecallEvaluation(
        trial_id=ground_truth.trial_id,
        presentation_tick=ground_truth.presentation_tick,
        recall_tick=recall_tick,
        target_count=len(targets),
        recalled_count=len(recalled),
        correct_count=correct,
        omission_count=omissions,
        false_recall_count=false_recalls,
        item_results=tuple(results),
    )
