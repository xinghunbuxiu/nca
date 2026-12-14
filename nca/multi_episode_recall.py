"""Multi-episode recall with competing candidates and source-local context."""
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
class EpisodeExperience:
    event_id: str
    presentation_tick: int
    signals: tuple[AttentionSignal, ...]
    context_signal_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class MultiEpisodeRecallResult:
    attention_by_event: tuple[tuple[str, AttentionResult], ...]
    report: RecallReport
    evaluation: RecallEvaluation
    individual_ledger_json: str
    individual_memory_json: str


def run_multi_episode_recall(
    *,
    trial_id: str,
    experiences: Iterable[EpisodeExperience],
    target_event_id: str,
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
) -> MultiEpisodeRecallResult:
    """Encode episodes and report content with provenance; score target afterward."""
    if not isinstance(trial_id, str) or not trial_id.strip():
        raise ValueError("trial_id must be non-empty")
    if not isinstance(attention_selector, AttentionSelector):
        raise TypeError("attention_selector must be an AttentionSelector")
    if not isinstance(recall_tick, int) or isinstance(recall_tick, bool) or recall_tick < 0:
        raise ValueError("recall_tick must be a non-negative integer")
    if isinstance(experiences, (str, bytes)):
        raise TypeError("experiences must be an iterable of EpisodeExperience values")
    items = tuple(experiences)
    if not items or any(not isinstance(item, EpisodeExperience) for item in items):
        raise ValueError("experiences must contain EpisodeExperience values")
    event_ids = tuple(item.event_id for item in items)
    if any(not isinstance(value, str) or not value.strip() for value in event_ids):
        raise ValueError("event IDs must be non-empty strings")
    if len(event_ids) != len(set(event_ids)):
        raise ValueError("episode event IDs must be unique")
    if target_event_id not in event_ids:
        raise ValueError("target event must be one of the supplied experiences")
    if any(not isinstance(item.presentation_tick, int)
           or isinstance(item.presentation_tick, bool)
           or item.presentation_tick < 0
           or item.presentation_tick > recall_tick for item in items):
        raise ValueError("presentation ticks must be non-negative and no later than recall")
    if tuple(item.presentation_tick for item in items) != tuple(
        sorted(item.presentation_tick for item in items)
    ):
        raise ValueError("experiences must be supplied in chronological order")

    ledger = EpisodeLedger()
    memory = MemoryAccessibility(ledger, decay_rate=memory_decay_rate)
    attention_rows = []
    stimulus_ids = []
    target_ids: tuple[str, ...] | None = None

    for experience in items:
        signals = tuple(experience.signals)
        if not signals or any(not isinstance(signal, AttentionSignal) for signal in signals):
            raise ValueError("each experience must contain AttentionSignal values")
        signal_ids = tuple(signal.signal_id for signal in signals)
        if len(signal_ids) != len(set(signal_ids)):
            raise ValueError("signal IDs must be unique within each experience")
        if any(not isinstance(value, str) or not value.strip() for value in signal_ids):
            raise ValueError("signal IDs must be non-empty strings")
        if (not isinstance(experience.context_signal_ids, tuple)
                or any(not isinstance(value, str) or not value.strip()
                       for value in experience.context_signal_ids)
                or len(experience.context_signal_ids) != len(set(experience.context_signal_ids))
                or not set(experience.context_signal_ids).issubset(signal_ids)):
            raise ValueError("context_signal_ids must be unique IDs present in the episode")
        stimulus_ids.extend(signal_ids)
        attention = attention_selector.select(signals, capacity=attention_capacity)
        attended_ids = tuple(signal.signal_id for signal in attention.attended)
        encoded_context = tuple(
            value for value in experience.context_signal_ids if value in set(attended_ids)
        )
        ledger.append(
            event_id=experience.event_id,
            event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={
                "attended_signal_ids": list(attended_ids),
                "context_signal_ids": list(encoded_context),
            },
        )
        encode_attended_signals(
            memory, experience.event_id, attention,
            tick=experience.presentation_tick,
            encoding_strength=encoding_strength,
        )
        attention_rows.append((experience.event_id, attention))
        if experience.event_id == target_event_id:
            target_ids = signal_ids

    report = form_recall_report(
        memory, cue_signature, tick=recall_tick,
        candidate_limit=candidate_limit,
        minimum_candidate_score=minimum_candidate_score,
        minimum_item_score=minimum_item_score,
        cue_strength=cue_strength,
    )
    frozen_report = tuple(report.recalled_signal_ids)
    ledger_snapshot = ledger.to_json()
    memory_snapshot = memory.to_json()

    ground_truth = ExperimentGroundTruth(
        trial_id=trial_id,
        stimulus_signal_ids=tuple(dict.fromkeys(stimulus_ids)),
        target_signal_ids=target_ids or (),
        presentation_tick=min(item.presentation_tick for item in items),
    )
    evaluation = evaluate_delayed_recall(
        ground_truth, frozen_report, recall_tick=recall_tick,
    )
    return MultiEpisodeRecallResult(
        attention_by_event=tuple(attention_rows),
        report=report,
        evaluation=evaluation,
        individual_ledger_json=ledger_snapshot,
        individual_memory_json=memory_snapshot,
    )
