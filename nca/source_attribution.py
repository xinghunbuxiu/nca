"""Context-cue-based source attribution, kept separate from content retrieval."""
from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Iterable, Mapping

from nca.recall_report import RecallReport


class SourceAttributionStatus(str, Enum):
    ATTRIBUTED = "ATTRIBUTED"
    AMBIGUOUS = "AMBIGUOUS"
    UNRESOLVED = "UNRESOLVED"


@dataclass(frozen=True)
class SourceAttribution:
    signal_id: str
    actual_source_event_ids: tuple[str, ...]
    attributed_source_event_ids: tuple[str, ...]
    context_scores: tuple[tuple[str, float], ...]
    status: SourceAttributionStatus

    @property
    def origin_is_ambiguous(self) -> bool:
        return len(self.actual_source_event_ids) > 1


def infer_source_attribution(
    report: RecallReport,
    context_cues_by_signal: Mapping[str, Iterable[str]],
    *,
    minimum_context_similarity: float = 0.1,
    ambiguity_margin: float = 0.05,
) -> tuple[SourceAttribution, ...]:
    """Infer episode attribution from recalled context cues, not item provenance.

    Actual source bindings remain intact. This deliberately separate process can
    choose the wrong episode when contextual cues overlap or are misleading.
    It never changes which content was retrieved.
    """
    if not isinstance(report, RecallReport):
        raise TypeError("report must be a RecallReport")
    if not isinstance(context_cues_by_signal, Mapping):
        raise TypeError("context_cues_by_signal must be a mapping")
    for name, value in (
        ("minimum_context_similarity", minimum_context_similarity),
        ("ambiguity_margin", ambiguity_margin),
    ):
        if (not isinstance(value, (int, float)) or isinstance(value, bool)
                or not math.isfinite(value) or not 0 <= value <= 1):
            raise ValueError(f"{name} must be between 0 and 1")

    output = []
    evidence_by_id = {item.signal_id: item for item in report.evidence}
    unknown = set(context_cues_by_signal) - set(evidence_by_id)
    if unknown:
        raise ValueError(f"context cues reference unrecalled items: {sorted(unknown)}")

    for item in report.evidence:
        raw_cues = context_cues_by_signal.get(item.signal_id, ())
        if isinstance(raw_cues, (str, bytes)):
            raise TypeError("each context cue must be an iterable of IDs, not a string")
        cues = tuple(raw_cues)
        if (any(not isinstance(value, str) or not value.strip() for value in cues)
                or len(cues) != len(set(cues))):
            raise ValueError("context cues must contain unique non-empty IDs")
        cue_set = set(cues)
        scores = []
        for binding in report.candidate_contexts:
            context_set = set(binding.context_signal_ids)
            similarity = (
                len(cue_set & context_set) / len(cue_set | context_set)
                if cue_set and context_set else 0.0
            )
            scores.append((binding.event_id, similarity))
        ranked = sorted(scores, key=lambda row: (-row[1], row[0]))
        if not ranked or ranked[0][1] < minimum_context_similarity:
            attributed = ()
            status = SourceAttributionStatus.UNRESOLVED
        elif len(ranked) > 1 and ranked[0][1] - ranked[1][1] <= ambiguity_margin:
            attributed = ()
            status = SourceAttributionStatus.AMBIGUOUS
        else:
            attributed = (ranked[0][0],)
            status = SourceAttributionStatus.ATTRIBUTED
        output.append(SourceAttribution(
            signal_id=item.signal_id,
            actual_source_event_ids=item.source_event_ids,
            attributed_source_event_ids=attributed,
            context_scores=tuple(sorted(scores)),
            status=status,
        ))
    return tuple(output)


def evaluate_source_attribution(
    results: Iterable[SourceAttribution],
) -> dict[str, int]:
    """Experiment-side score; does not feed truth back into attribution."""
    rows = tuple(results)
    if any(not isinstance(row, SourceAttribution) for row in rows):
        raise TypeError("results must contain SourceAttribution values")
    correct = misattributed = unresolved = 0
    for row in rows:
        if row.status is not SourceAttributionStatus.ATTRIBUTED:
            unresolved += 1
        elif row.attributed_source_event_ids[0] in row.actual_source_event_ids:
            correct += 1
        else:
            misattributed += 1
    return {
        "evaluated_count": len(rows),
        "correct_attribution_count": correct,
        "misattributed_count": misattributed,
        "unresolved_count": unresolved,
    }
