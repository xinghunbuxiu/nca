"""Associations formed from attended sensory co-occurrence and temporal proximity."""
from __future__ import annotations
import math
from dataclasses import dataclass
from itertools import combinations
from typing import Iterable
from nca.attention import AttentionResult

@dataclass(frozen=True)
class SensoryFrame:
    frame_id: str
    tick: int
    attention: AttentionResult

@dataclass(frozen=True)
class SensoryAssociation:
    left_signal_id: str
    right_signal_id: str
    simultaneous_count: int
    temporal_count: int
    temporal_weight: float
    strength: float
    source_frame_ids: tuple[str, ...]

class SensoryAssociationBuilder:
    """Build auditable, non-causal links from attended signals only."""
    def __init__(self, *, temporal_window: int = 3, temporal_scale: float = 2.0,
                 repetition_gain: float = 0.35) -> None:
        if not isinstance(temporal_window, int) or isinstance(temporal_window, bool) or temporal_window < 0:
            raise ValueError("temporal_window must be a non-negative integer")
        if not math.isfinite(temporal_scale) or temporal_scale <= 0:
            raise ValueError("temporal_scale must be finite and positive")
        if not math.isfinite(repetition_gain) or repetition_gain < 0:
            raise ValueError("repetition_gain must be finite and non-negative")
        self.temporal_window = temporal_window
        self.temporal_scale = float(temporal_scale)
        self.repetition_gain = float(repetition_gain)
        self._frames: list[SensoryFrame] = []

    @staticmethod
    def _validate_frame(frame: SensoryFrame) -> tuple[str, ...]:
        if not isinstance(frame, SensoryFrame):
            raise TypeError("frames must contain SensoryFrame values")
        if not isinstance(frame.frame_id, str) or not frame.frame_id.strip():
            raise ValueError("frame_id must be non-empty")
        if not isinstance(frame.tick, int) or isinstance(frame.tick, bool) or frame.tick < 0:
            raise ValueError("tick must be a non-negative integer")
        if not isinstance(frame.attention, AttentionResult):
            raise TypeError("attention must be an AttentionResult")
        ids = tuple(item.signal_id for item in frame.attention.attended)
        if any(not isinstance(x, str) or not x.strip() for x in ids):
            raise ValueError("attended signal IDs must be non-empty")
        if len(ids) != len(set(ids)):
            raise ValueError("attended signal IDs must be unique")
        return ids

    def add_frame(self, frame: SensoryFrame) -> None:
        ids = self._validate_frame(frame)
        if any(item.frame_id == frame.frame_id for item in self._frames):
            raise ValueError("frame_id values must be unique")
        if self._frames and frame.tick < self._frames[-1].tick:
            raise ValueError("frames must be added in non-decreasing tick order")
        if set(ids).intersection(frame.attention.unattended_signal_ids):
            raise ValueError("a signal cannot be both attended and unattended")
        self._frames.append(frame)

    def extend(self, frames: Iterable[SensoryFrame]) -> None:
        for frame in frames:
            self.add_frame(frame)

    @property
    def associations(self) -> tuple[SensoryAssociation, ...]:
        evidence: dict[tuple[str, str], list] = {}
        for index, current in enumerate(self._frames):
            current_ids = set(item.signal_id for item in current.attention.attended)
            for left, right in combinations(sorted(current_ids), 2):
                row = evidence.setdefault((left, right), [0, 0, 0.0, []])
                row[0] += 1
                row[3].append(current.frame_id)
            prior_index = index - 1
            while prior_index >= 0:
                prior = self._frames[prior_index]
                distance = current.tick - prior.tick
                if distance > self.temporal_window:
                    break
                if distance > 0:
                    prior_ids = {item.signal_id for item in prior.attention.attended}
                    for left, right in combinations(sorted(prior_ids | current_ids), 2):
                        crosses_frames = ((left in prior_ids and right in current_ids)
                                          or (right in prior_ids and left in current_ids))
                        if not crosses_frames:
                            continue
                        row = evidence.setdefault((left, right), [0, 0, 0.0, []])
                        row[1] += 1
                        row[2] += math.exp(-distance / self.temporal_scale)
                        row[3].extend((prior.frame_id, current.frame_id))
                prior_index -= 1
        output = []
        for (left, right), (simultaneous, temporal, temporal_weight, sources) in sorted(evidence.items()):
            strength = 1.0 - math.exp(-self.repetition_gain * (simultaneous + temporal_weight))
            output.append(SensoryAssociation(
                left, right, simultaneous, temporal, temporal_weight,
                min(1.0, max(0.0, strength)), tuple(dict.fromkeys(sources))))
        return tuple(output)
