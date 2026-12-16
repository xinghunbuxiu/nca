"""Prototype 130: unlabeled relation patterns from repeated signal changes."""
from dataclasses import dataclass
from itertools import combinations
from typing import Iterable


@dataclass(frozen=True)
class SignalValue:
    signal_id: str
    value: float

    def __post_init__(self):
        if not self.signal_id:
            raise ValueError("signal_id is required")


@dataclass(frozen=True)
class ObservationFrame:
    frame_id: str
    values: tuple[SignalValue, ...]

    def __post_init__(self):
        if not self.frame_id:
            raise ValueError("frame_id is required")
        ids = [item.signal_id for item in self.values]
        if len(ids) != len(set(ids)):
            raise ValueError("signal IDs must be unique within a frame")


@dataclass(frozen=True)
class PairTransition:
    before_frame_id: str
    after_frame_id: str
    first_signal_id: str
    second_signal_id: str
    first_delta: float
    second_delta: float
    pattern: str


@dataclass(frozen=True)
class RelationPattern:
    first_signal_id: str
    second_signal_id: str
    status: str
    observations: tuple[PairTransition, ...]


@dataclass(frozen=True)
class StructuralResult:
    patterns: tuple[RelationPattern, ...]
    unpaired_transitions: tuple[tuple[str, str], ...]


class SignalRelationInducer:
    """Compare change directions only; infer no entity, role, meaning, or cause."""

    def induce(self, frames: Iterable[ObservationFrame]) -> StructuralResult:
        sequence = tuple(frames)
        ids = [frame.frame_id for frame in sequence]
        if len(ids) != len(set(ids)):
            raise ValueError("frame IDs must be unique")
        collected = {}
        unpaired = []
        for before, after in zip(sequence, sequence[1:]):
            left = {item.signal_id: item.value for item in before.values}
            right = {item.signal_id: item.value for item in after.values}
            shared = sorted(set(left) & set(right))
            if len(shared) < 2:
                unpaired.append((before.frame_id, after.frame_id))
                continue
            for first, second in combinations(shared, 2):
                dx, dy = right[first] - left[first], right[second] - left[second]
                if dx == 0.0 or dy == 0.0:
                    continue
                kind = "SAME_DIRECTION" if (dx > 0) == (dy > 0) else "OPPOSITE_DIRECTION"
                collected.setdefault((first, second), []).append(
                    PairTransition(before.frame_id, after.frame_id, first, second, dx, dy, kind)
                )
        patterns = []
        for (first, second), observations in sorted(collected.items()):
            kinds = {item.pattern for item in observations}
            status = ("INSUFFICIENT" if len(observations) < 2 else
                      next(iter(kinds)) if len(kinds) == 1 else "VARIABLE")
            patterns.append(RelationPattern(first, second, status, tuple(observations)))
        return StructuralResult(tuple(patterns), tuple(unpaired))
