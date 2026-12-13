"""Bridge finite-capacity attention into episodic memory encoding.

Only attended signal identifiers become memory cues. Unattended identifiers
are deliberately not copied into the individual's memory trace or ledger.
Encoding strength remains a separate experimental variable.
"""
from __future__ import annotations

from nca.attention import AttentionResult
from nca.memory_accessibility import MemoryAccessibility, MemoryTrace


def encode_attended_signals(
    memory: MemoryAccessibility,
    event_id: str,
    attention: AttentionResult,
    *,
    tick: int,
    encoding_strength: float,
) -> MemoryTrace | None:
    """Encode only signals selected by attention; return None if none were selected."""
    if not isinstance(memory, MemoryAccessibility):
        raise TypeError("memory must be a MemoryAccessibility")
    if not isinstance(attention, AttentionResult):
        raise TypeError("attention must be an AttentionResult")
    attended_ids = tuple(item.signal_id for item in attention.attended)
    if not attended_ids:
        return None
    if len(attended_ids) != len(set(attended_ids)):
        raise ValueError("attended signal IDs must be unique")
    return memory.encode(
        event_id,
        cue_signature=attended_ids,
        tick=tick,
        encoding_strength=encoding_strength,
    )
