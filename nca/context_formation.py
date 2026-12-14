"""Derive current recall context from the individual's attended perception."""
from __future__ import annotations

from collections.abc import Mapping
from nca.attention import AttentionResult
from nca.recall_report import RecallReport


def derive_current_context_cues(
    report: RecallReport,
    perceptual_frames_by_signal: Mapping[str, AttentionResult],
) -> dict[str, tuple[str, ...]]:
    """Build per-item context cues from attended signals in current perception.

    Each frame is the individual's current sensory/attention state while
    considering one recalled item. The recalled item itself is excluded, so it
    cannot provide its own source-attribution cue. No episode IDs, source
    bindings, target labels, or hidden world state are read.
    """
    if not isinstance(report, RecallReport):
        raise TypeError("report must be a RecallReport")
    if not isinstance(perceptual_frames_by_signal, Mapping):
        raise TypeError("perceptual_frames_by_signal must be a mapping")
    recalled = set(report.recalled_signal_ids)
    unknown = set(perceptual_frames_by_signal) - recalled
    if unknown:
        raise ValueError(f"frames reference unrecalled items: {sorted(unknown)}")
    output: dict[str, tuple[str, ...]] = {}
    for signal_id, frame in perceptual_frames_by_signal.items():
        if not isinstance(frame, AttentionResult):
            raise TypeError("perceptual frames must be AttentionResult values")
        attended_ids = tuple(item.signal_id for item in frame.attended)
        if len(attended_ids) != len(set(attended_ids)):
            raise ValueError("attended signal IDs must be unique")
        output[signal_id] = tuple(value for value in attended_ids if value != signal_id)
    return output
