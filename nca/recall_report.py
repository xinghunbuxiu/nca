"""Form a bounded individual-facing recall report from retrieved memory candidates.

Retrieval candidates are not themselves a report. This module applies a finite
report capacity and evidence threshold, then exposes which remembered cues
support each reported item. It has no access to experiment ground truth.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

from nca.memory_accessibility import MemoryAccessibility, MemoryCandidate


@dataclass(frozen=True)
class RecallEvidence:
    signal_id: str
    support_score: float
    source_event_ids: tuple[str, ...]


@dataclass(frozen=True)
class RecallReport:
    recall_tick: int
    candidate_event_ids: tuple[str, ...]
    candidate_scores: tuple[tuple[str, float], ...]
    recalled_signal_ids: tuple[str, ...]
    evidence: tuple[RecallEvidence, ...]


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
    """Retrieve, rank, and report remembered cue IDs under bounded capacity.

    Candidate competition is represented by deterministic score ranking and
    truncation to candidate_limit. An item is reported only when at least one
    selected episode supports it above minimum_item_score. The strongest
    supporting candidate determines its score; repeated episodes do not
    artificially sum into certainty. This is structured cue recall, not
    semantic reconstruction or a false-memory generator.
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
        cue_signature, tick=tick, limit=max(candidate_limit, 1),
        minimum_score=minimum_candidate_score, cue_strength=cue_strength,
    )[:candidate_limit]
    traces = {trace.event_id: trace for trace in memory.traces}
    support: dict[str, tuple[float, set[str]]] = {}
    for candidate in candidates:
        trace = traces[candidate.event_id]
        for signal_id in trace.cue_signature:
            current = support.get(signal_id)
            if current is None:
                support[signal_id] = (candidate.retrieval_score, {candidate.event_id})
            else:
                # Keep every selected episode that contains this item as a
                # possible source, while retaining the strongest score only.
                current[1].add(candidate.event_id)
                if candidate.retrieval_score > current[0]:
                    support[signal_id] = (candidate.retrieval_score, current[1])

    evidence = tuple(
        RecallEvidence(signal_id, score, tuple(sorted(event_ids)))
        for signal_id, (score, event_ids) in sorted(support.items())
        if score >= minimum_item_score
    )
    return RecallReport(
        recall_tick=tick,
        candidate_event_ids=tuple(item.event_id for item in candidates),
        candidate_scores=tuple((item.event_id, item.retrieval_score) for item in candidates),
        recalled_signal_ids=tuple(item.signal_id for item in evidence),
        evidence=evidence,
    )
