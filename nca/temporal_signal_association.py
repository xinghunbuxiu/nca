"""Descriptive temporal associations over raw sensory frames; not causal inference."""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from math import isfinite
from nca.sensory_signal_bridge import SensorySignalObservation

SignalKey = tuple[str, str, tuple[float, float]]

class TemporalRelation(str, Enum):
    SIMULTANEOUS_ASSOCIATION = "SIMULTANEOUS_ASSOCIATION"
    PRECEDES_ASSOCIATION = "PRECEDES_ASSOCIATION"
    NO_ASSOCIATION = "NO_ASSOCIATION"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"

@dataclass(frozen=True)
class TemporalAssociation:
    source: SignalKey
    target: SignalKey
    lag: int
    relation: TemporalRelation
    source_occurrences: int
    opportunities: int
    joint_occurrences: int
    target_occurrences: int
    conditional_probability: float | None
    baseline_probability: float | None
    lift: float | None

class TemporalSignalAssociationLearner:
    """Count simultaneous and lagged associations; ticks are not milliseconds."""
    def __init__(self, *, max_lag: int = 3, activity_threshold: float = 0.1,
                 minimum_support: int = 2, minimum_lift: float = 1.5) -> None:
        if not isinstance(max_lag, int) or isinstance(max_lag, bool) or max_lag < 0:
            raise ValueError("max_lag must be a non-negative integer")
        if not isinstance(minimum_support, int) or isinstance(minimum_support, bool) or minimum_support < 1:
            raise ValueError("minimum_support must be a positive integer")
        if isinstance(activity_threshold, bool) or not isfinite(float(activity_threshold)) or not 0 <= activity_threshold <= 1:
            raise ValueError("activity_threshold must be finite and in [0, 1]")
        if isinstance(minimum_lift, bool) or not isfinite(float(minimum_lift)) or minimum_lift < 1:
            raise ValueError("minimum_lift must be finite and >= 1")
        self.max_lag, self.activity_threshold = max_lag, float(activity_threshold)
        self.minimum_support, self.minimum_lift = minimum_support, float(minimum_lift)
        self._frames: dict[int, dict[SignalKey, bool]] = {}
        self._keys: set[SignalKey] = set()

    @property
    def observed_ticks(self) -> tuple[int, ...]:
        return tuple(sorted(self._frames))

    def observe_frame(self, signals: tuple[SensorySignalObservation, ...]) -> None:
        if not isinstance(signals, tuple) or not signals:
            raise ValueError("signals must be a non-empty tuple")
        if any(not isinstance(x, SensorySignalObservation) for x in signals):
            raise TypeError("signals must contain SensorySignalObservation values")
        ticks = {x.source_tick for x in signals}
        if len(ticks) != 1:
            raise ValueError("one frame must contain exactly one source tick")
        tick = next(iter(ticks))
        if tick in self._frames or (self._frames and tick <= max(self._frames)):
            raise ValueError("frames must have unique, strictly increasing ticks")
        frame = {}
        for x in signals:
            key = (x.modality, x.channel, x.location)
            if key in frame:
                raise ValueError("duplicate signal key in frame")
            frame[key] = x.activation >= self.activity_threshold
            self._keys.add(key)
        self._frames[tick] = frame

    def assess(self) -> tuple[TemporalAssociation, ...]:
        ticks, keys, out = self.observed_ticks, sorted(self._keys), []
        for lag in range(self.max_lag + 1):
            pairs = [(t, t + lag) for t in ticks if t + lag in self._frames]
            if not pairs:
                continue
            for source in keys:
                for target in keys:
                    if lag == 0 and source == target:
                        continue
                    # A pair is evaluable only when both channels were sampled
                    # at their respective ticks. Missing keys are unknown.
                    eligible = [(a, b) for a, b in pairs
                                if source in self._frames[a] and target in self._frames[b]]
                    if not eligible:
                        continue
                    src_n = sum(self._frames[a][source] for a, _ in eligible)
                    if not src_n:
                        continue
                    joint = sum(self._frames[a][source] and self._frames[b][target]
                                for a, b in eligible)
                    target_observed = [self._frames[b][target] for _, b in pairs
                                       if target in self._frames[b]]
                    tgt_n = sum(target_observed)
                    baseline = tgt_n / len(target_observed) if target_observed else 0.0
                    conditional = joint / src_n
                    lift = conditional / baseline if baseline else None
                    if src_n < self.minimum_support or baseline == 0:
                        status = TemporalRelation.INSUFFICIENT_DATA
                    elif joint >= self.minimum_support and lift is not None and lift >= self.minimum_lift:
                        status = (TemporalRelation.SIMULTANEOUS_ASSOCIATION if lag == 0
                                  else TemporalRelation.PRECEDES_ASSOCIATION)
                    else:
                        status = TemporalRelation.NO_ASSOCIATION
                    out.append(TemporalAssociation(source, target, lag, status, src_n,
                                len(eligible), joint, tgt_n, conditional, baseline, lift))
        return tuple(out)

    def associations(self) -> tuple[TemporalAssociation, ...]:
        return tuple(x for x in self.assess() if x.relation in (
            TemporalRelation.SIMULTANEOUS_ASSOCIATION, TemporalRelation.PRECEDES_ASSOCIATION))
