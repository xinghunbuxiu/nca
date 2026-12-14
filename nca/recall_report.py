"""Bounded episodic recall reports with explicit source/context bindings."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

from nca.memory_accessibility import MemoryAccessibility


@dataclass(frozen=True)
class RecallSourceBinding:
    """One actual episode that supports an item, with context encoded there."""
    event_id: str
    context_signal_ids: tuple[str, ...]


@dataclass(frozen=True)
class RecallEvidence:
    signal_id: str
    support_score: float
    source_event_ids: tuple[str, ...]
    source_bindings: tuple[RecallSourceBinding, ...]

    @property
    def attribution_status(self) -> str:
        """UNIQUE only when exactly one selected source episode supports the item."""
        return "UNIQUE" if len(self.source_bindings) == 1 else "AMBIGUOUS"


@dataclass(frozen=True)
class RecallReport:
    recall_tick: int
    candidate_event_ids: tuple[str, ...]
    candidate_scores: tuple[tuple[str, float], ...]
    recalled_signal_ids: tuple[str, ...]
    evidence: tuple[RecallEvidence, ...]
    candidate_contexts: tuple[RecallSourceBinding, ...]


def form_recall_report(
    memory: MemoryAccessibility,
    cue_signature: Iterable[str],
    *,
    tick: int,
    candidate_limit: int = 3,
    minimum_candidate_score: float = 0.0,
    minimum_item_score: float = 0.0,
    cue_strength: float = 1.0,
) -> RecallReport:
    """Retrieve, rank, and report remembered cues with source-local contexts.

    Context is copied only from the selected episode's own ledger payload.
    Multiple source episodes remain explicitly ambiguous; no source is guessed.
    """
    if not isinstance(memory, MemoryAccessibility):
        raise TypeError("memory must be a MemoryAccessibility")
    if not isinstance(tick, int) or isinstance(tick, bool) or tick < 0:
        raise ValueError("tick must be a non-negative integer")
    if not isinstance(candidate_limit, int) or isinstance(candidate_limit, bool) or candidate_limit < 1:
        raise ValueError("candidate_limit must be a positive integer")
    for name, value in (
        ("minimum_candidate_score", minimum_candidate_score),
        ("minimum_item_score", minimum_item_score),
        ("cue_strength", cue_strength),
    ):
        if (not isinstance(value, (int, float)) or isinstance(value, bool)
                or not math.isfinite(value) or not 0 <= value <= 1):
            raise ValueError(f"{name} must be between 0 and 1")

    candidates = memory.retrieve(
        cue_signature, tick=tick, limit=candidate_limit,
        minimum_score=minimum_candidate_score, cue_strength=cue_strength,
    )
    traces = {trace.event_id: trace for trace in memory.traces}
    support: dict[str, tuple[float, dict[str, RecallSourceBinding]]] = {}
    candidate_contexts = []
    for candidate in candidates:
        trace = traces[candidate.event_id]
        event = memory.ledger.get(candidate.event_id)
        raw_context = event.payload.get("context_signal_ids", [])
        if (not isinstance(raw_context, list)
                or any(not isinstance(value, str) or not value.strip() for value in raw_context)
                or len(raw_context) != len(set(raw_context))
                or not set(raw_context).issubset(trace.cue_signature)):
            raise ValueError("episode context must be unique encoded signal IDs")
        binding_context = tuple(raw_context)
        candidate_contexts.append(RecallSourceBinding(candidate.event_id, binding_context))
        for signal_id in trace.cue_signature:
            current = support.get(signal_id)
            binding = RecallSourceBinding(candidate.event_id, binding_context)
            if current is None:
                support[signal_id] = (candidate.retrieval_score, {candidate.event_id: binding})
            else:
                current[1][candidate.event_id] = binding
                if candidate.retrieval_score > current[0]:
                    support[signal_id] = (candidate.retrieval_score, current[1])

    evidence = tuple(
        RecallEvidence(
            signal_id=signal_id,
            support_score=score,
            source_event_ids=tuple(sorted(bindings)),
            source_bindings=tuple(bindings[event_id] for event_id in sorted(bindings)),
        )
        for signal_id, (score, bindings) in sorted(support.items())
        if score >= minimum_item_score
    )
    return RecallReport(
        recall_tick=tick,
        candidate_event_ids=tuple(item.event_id for item in candidates),
        candidate_scores=tuple((item.event_id, item.retrieval_score) for item in candidates),
        recalled_signal_ids=tuple(item.signal_id for item in evidence),
        evidence=evidence,
        candidate_contexts=tuple(candidate_contexts),
    )
