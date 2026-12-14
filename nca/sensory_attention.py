"""Connect a transduced sensory frame to finite-capacity attention and episodic encoding.

Signal identity denotes a repeatable receptor channel at a body location.
Frame identity denotes one occurrence in time. They are deliberately distinct:
memory cues can recur across frames while provenance still points to the exact
episode that supplied an attended occurrence.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from nca.attention import AttentionResult, AttentionSelector, AttentionSignal
from nca.attentional_encoding import encode_attended_signals
from nca.episode_memory import EpisodeEvent, EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility, MemoryTrace
from nca.sensory_signal_bridge import SensorySignalObservation


@dataclass(frozen=True)
class EncodedSensoryFrame:
    event: EpisodeEvent
    attention: AttentionResult
    signal_ids: tuple[str, ...]
    memory_trace: MemoryTrace | None


def sensory_signal_id(signal: SensorySignalObservation) -> str:
    """Return a stable cue identity for one modality/channel/body location."""
    if not isinstance(signal, SensorySignalObservation):
        raise TypeError("signal must be a SensorySignalObservation")
    location = [float(value) for value in signal.location]
    identity = json.dumps([signal.modality, signal.channel, location], ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return f"sensory-cue:{identity}"


def encode_sensory_frame(*, frame_id: str, signals: tuple[SensorySignalObservation, ...],
                         selector: AttentionSelector, attention_capacity: float,
                         ledger: EpisodeLedger, memory: MemoryAccessibility,
                         encoding_strength: float) -> EncodedSensoryFrame:
    """Attend to active transduced channels and encode only attended channels.

    Zero-activity channels are not presented to attention as if they were
    sensory events. The ledger stores only attended observations; unattended
    signal identities remain outside the individual episodic record.
    """
    if not isinstance(frame_id, str) or not frame_id.strip():
        raise ValueError("frame_id must be non-empty")
    if not isinstance(signals, tuple) or not signals:
        raise ValueError("signals must be a non-empty tuple")
    if any(not isinstance(item, SensorySignalObservation) for item in signals):
        raise TypeError("signals must contain SensorySignalObservation values")
    if not isinstance(selector, AttentionSelector):
        raise TypeError("selector must be an AttentionSelector")
    if not isinstance(ledger, EpisodeLedger):
        raise TypeError("ledger must be an EpisodeLedger")
    if not isinstance(memory, MemoryAccessibility) or memory.ledger is not ledger:
        raise ValueError("memory must use the supplied episode ledger")
    ticks = {item.source_tick for item in signals}
    if len(ticks) != 1:
        raise ValueError("one sensory frame must contain exactly one source tick")
    identities = tuple(sensory_signal_id(item) for item in signals)
    if len(identities) != len(set(identities)):
        raise ValueError("sensory signal identities must be unique within a frame")
    active = tuple((identity, item) for identity, item in zip(identities, signals)
                   if item.activation > 0.0 or item.change_magnitude > 0.0)
    attention_inputs = tuple(AttentionSignal(
        signal_id=identity, modality=item.modality, magnitude=item.activation,
        change_magnitude=item.change_magnitude,
    ) for identity, item in active)
    attention = selector.select(attention_inputs, capacity=attention_capacity)
    attended_ids = tuple(item.signal_id for item in attention.attended)
    attended_set = set(attended_ids)
    attended_observations = [
        {"signal_id": identity, **item.to_dict()}
        for identity, item in active if identity in attended_set
    ]
    event = ledger.append(
        event_id=f"sensory:{frame_id}", event_type=EpisodeEventType.SENSORY_SIGNAL,
        source=EvidenceSource.SELF_PERCEPTION,
        payload={
            "frame_id": frame_id, "source_tick": next(iter(ticks)),
            "attended_signal_ids": list(attended_ids),
            "attended_signals": attended_observations,
            "semantic_interpretation": None,
        },
    )
    trace = encode_attended_signals(memory, event.event_id, attention,
                                    tick=next(iter(ticks)), encoding_strength=encoding_strength)
    return EncodedSensoryFrame(event, attention, identities, trace)
