"""Form recall context from current perception plus independent associative memories."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from nca.attention import AttentionResult
from nca.memory_accessibility import MemoryAccessibility
from nca.recall_report import RecallReport


@dataclass(frozen=True)
class RecallContextFormation:
    signal_id: str
    perceptual_cues: tuple[str, ...]
    associative_memory_cues: tuple[str, ...]
    associative_memory_event_ids: tuple[str, ...]

    @property
    def combined_cues(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(self.perceptual_cues + self.associative_memory_cues))


def derive_context_from_perception_and_memory(
    report: RecallReport,
    perceptual_frames_by_signal: Mapping[str, AttentionResult],
    memory: MemoryAccessibility,
    *,
    tick: int,
    max_hops: int = 2,
    spread_factor: float = 0.65,
    minimum_activation: float = 0.1,
    memory_candidate_limit: int = 20,
) -> tuple[RecallContextFormation, ...]:
    """Derive separate perceptual and associative-memory context channels.

    Associative activation starts only from currently attended perceptual cues.
    Memory traces that are themselves recall candidates, contain any currently
    recalled item, or were reached through an edge supplied by a recall candidate
    are excluded. This prevents a recalled item/source episode from certifying
    its own attribution. No actual source binding or target-event role is read.
    """
    if not isinstance(report, RecallReport):
        raise TypeError("report must be a RecallReport")
    if not isinstance(memory, MemoryAccessibility):
        raise TypeError("memory must be a MemoryAccessibility")
    if not isinstance(perceptual_frames_by_signal, Mapping):
        raise TypeError("perceptual_frames_by_signal must be a mapping")
    if not isinstance(tick, int) or isinstance(tick, bool) or tick < 0:
        raise ValueError("tick must be a non-negative integer")

    recalled_ids = set(report.recalled_signal_ids)
    unknown = set(perceptual_frames_by_signal) - recalled_ids
    if unknown:
        raise ValueError(f"frames reference unrecalled items: {sorted(unknown)}")
    report_candidate_ids = set(report.candidate_event_ids)
    traces = {trace.event_id: trace for trace in memory.traces}
    output = []

    for signal_id in report.recalled_signal_ids:
        frame = perceptual_frames_by_signal.get(signal_id)
        if frame is not None and not isinstance(frame, AttentionResult):
            raise TypeError("perceptual frames must be AttentionResult values")
        perceptual = ()
        if frame is not None:
            attended_ids = tuple(item.signal_id for item in frame.attended)
            if len(attended_ids) != len(set(attended_ids)):
                raise ValueError("attended signal IDs must be unique")
            perceptual = tuple(value for value in attended_ids if value != signal_id)

        associative_cues: list[str] = []
        associative_events: list[str] = []
        if perceptual:
            candidates = memory.retrieve_associative(
                perceptual, tick=tick, max_hops=max_hops,
                spread_factor=spread_factor,
                minimum_activation=minimum_activation,
                limit=memory_candidate_limit,
            )
            for candidate in candidates:
                if candidate.event_id in report_candidate_ids:
                    continue
                if report_candidate_ids.intersection(candidate.association_event_ids):
                    continue
                trace = traces.get(candidate.event_id)
                if trace is None:
                    raise ValueError("associative candidate has no encoded memory trace")
                if recalled_ids.intersection(trace.cue_signature):
                    continue
                associative_events.append(candidate.event_id)
                for cue in trace.cue_signature:
                    if cue not in perceptual and cue not in recalled_ids:
                        associative_cues.append(cue)

        output.append(RecallContextFormation(
            signal_id=signal_id,
            perceptual_cues=perceptual,
            associative_memory_cues=tuple(dict.fromkeys(associative_cues)),
            associative_memory_event_ids=tuple(dict.fromkeys(associative_events)),
        ))
    return tuple(output)
