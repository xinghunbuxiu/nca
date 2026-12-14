"""End-to-end delayed-recall experiment with separated individual and evaluator stages."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from nca.attention import AttentionResult, AttentionSelector, AttentionSignal
from nca.attentional_encoding import encode_attended_signals
from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility
from nca.recall_evaluation import (
    ExperimentGroundTruth, RecallEvaluation, evaluate_delayed_recall,
)
from nca.recall_report import RecallReport, form_recall_report


@dataclass(frozen=True)
class DelayedRecallTrialResult:
    attention: AttentionResult
    report: RecallReport
    evaluation: RecallEvaluation
    individual_ledger_json: str
    individual_memory_json: str


def run_delayed_recall_trial(
    *,
    trial_id: str,
    signals: Iterable[AttentionSignal],
    target_signal_ids: Iterable[str],
    presentation_tick: int,
    recall_tick: int,
    attention_selector: AttentionSelector,
    attention_capacity: float,
    encoding_strength: float,
    cue_signature: Iterable[str],
    memory_decay_rate: float = 0.02,
    candidate_limit: int = 3,
    minimum_candidate_score: float = 0.0,
    minimum_item_score: float = 0.0,
    cue_strength: float = 1.0,
) -> DelayedRecallTrialResult:
    """Run individual-facing stages first; construct and consult truth only afterward.

    The target set is held by this experiment-side orchestration function. It is
    not included in the sensory episode payload, memory trace, or recall API.
    The report is fully formed before the evaluator receives the ground truth.
    """
    if not isinstance(trial_id, str) or not trial_id.strip():
        raise ValueError("trial_id must be non-empty")
    if not isinstance(attention_selector, AttentionSelector):
        raise TypeError("attention_selector must be an AttentionSelector")
    if (not isinstance(presentation_tick, int) or isinstance(presentation_tick, bool)
            or presentation_tick < 0):
        raise ValueError("presentation_tick must be a non-negative integer")
    if (not isinstance(recall_tick, int) or isinstance(recall_tick, bool)
            or recall_tick < presentation_tick):
        raise ValueError("recall_tick must be at or after presentation_tick")

    stimulus = tuple(signals)
    if any(not isinstance(item, AttentionSignal) for item in stimulus):
        raise TypeError("signals must contain AttentionSignal values")
    stimulus_ids = tuple(item.signal_id for item in stimulus)
    if len(stimulus_ids) != len(set(stimulus_ids)):
        raise ValueError("stimulus signal IDs must be unique")
    if not stimulus_ids:
        raise ValueError("at least one stimulus signal is required")

    targets = tuple(target_signal_ids)
    if isinstance(target_signal_ids, (str, bytes)):
        raise TypeError("target_signal_ids must be an iterable of IDs, not a string")
    if any(not isinstance(item, str) or not item.strip() for item in targets):
        raise ValueError("target IDs must be non-empty strings")
    if len(targets) != len(set(targets)):
        raise ValueError("target IDs must be unique")
    if not set(targets).issubset(stimulus_ids):
        raise ValueError("target IDs must be among presented signals")

    ledger = EpisodeLedger()
    memory = MemoryAccessibility(ledger, decay_rate=memory_decay_rate)
    attention = attention_selector.select(stimulus, capacity=attention_capacity)

    # Only selected signal IDs enter the individual's episode payload.
    event_id = f"trial:{trial_id}:presentation"
    ledger.append(
        event_id=event_id,
        event_type=EpisodeEventType.PERCEPTION,
        source=EvidenceSource.SELF_PERCEPTION,
        payload={"attended_signal_ids": [item.signal_id for item in attention.attended]},
    )
    encode_attended_signals(
        memory, event_id, attention, tick=presentation_tick,
        encoding_strength=encoding_strength,
    )

    report = form_recall_report(
        memory, cue_signature, tick=recall_tick,
        candidate_limit=candidate_limit,
        minimum_candidate_score=minimum_candidate_score,
        minimum_item_score=minimum_item_score,
        cue_strength=cue_strength,
    )
    # Freeze the individual's output before creating or consulting evaluator truth.
    frozen_report = tuple(report.recalled_signal_ids)
    individual_ledger_json = ledger.to_json()
    individual_memory_json = memory.to_json()

    ground_truth = ExperimentGroundTruth(
        trial_id=trial_id,
        stimulus_signal_ids=stimulus_ids,
        target_signal_ids=targets,
        presentation_tick=presentation_tick,
    )
    evaluation = evaluate_delayed_recall(
        ground_truth, frozen_report, recall_tick=recall_tick,
    )
    return DelayedRecallTrialResult(
        attention=attention,
        report=report,
        evaluation=evaluation,
        individual_ledger_json=individual_ledger_json,
        individual_memory_json=individual_memory_json,
    )
