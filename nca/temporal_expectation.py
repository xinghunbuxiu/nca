"""Experience-derived, revisable expectations over observed sensory signals.

These are descriptive statistical expectations, not causal beliefs or calibrated
human probabilities. Missing channels are unknown, never silently treated as zero.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from nca.sensory_signal_bridge import SensorySignalObservation
from nca.temporal_signal_association import SignalKey, TemporalRelation, TemporalSignalAssociationLearner

class ExpectationStatus(str, Enum):
    ACTIVE = "ACTIVE"
    WEAKENED = "WEAKENED"

@dataclass(frozen=True)
class TemporalExpectation:
    source: SignalKey
    target: SignalKey
    lag: int
    support: int
    successes: int
    misses: int
    unobserved: int
    confidence: float
    status: ExpectationStatus
    created_tick: int
    last_updated_tick: int
    source_event_ids: tuple[str, ...]

class TemporalExpectationMemory:
    """Turn repeated temporal associations into expectations tested by later frames."""
    def __init__(self, *, minimum_support: int = 2, weaken_below: float = 0.5) -> None:
        if not isinstance(minimum_support, int) or isinstance(minimum_support, bool) or minimum_support < 1:
            raise ValueError("minimum_support must be a positive integer")
        if isinstance(weaken_below, bool) or not 0.0 <= float(weaken_below) <= 1.0:
            raise ValueError("weaken_below must be in [0, 1]")
        self.minimum_support = minimum_support
        self.weaken_below = float(weaken_below)
        self._expectations: dict[tuple[SignalKey, SignalKey, int], TemporalExpectation] = {}
        self._event_ids: dict[int, str] = {}
        self._seen_event_ids: set[str] = set()
        self._pending: dict[int, list[tuple[tuple[SignalKey, SignalKey, int], str]]] = {}
        self._last_tick: int | None = None

    @property
    def expectations(self) -> tuple[TemporalExpectation, ...]:
        return tuple(self._expectations[key] for key in sorted(self._expectations))

    def learn_from(self, learner: TemporalSignalAssociationLearner) -> tuple[TemporalExpectation, ...]:
        """Create candidates from repeated association evidence already observed."""
        if not isinstance(learner, TemporalSignalAssociationLearner):
            raise TypeError("learner must be a TemporalSignalAssociationLearner")
        ticks = learner.observed_ticks
        if not ticks:
            return self.expectations
        if self._last_tick is None:
            self._last_tick = ticks[-1]
        for association in learner.associations():
            if association.relation not in (TemporalRelation.SIMULTANEOUS_ASSOCIATION,
                                             TemporalRelation.PRECEDES_ASSOCIATION):
                continue
            if association.source_occurrences < self.minimum_support:
                continue
            key = (association.source, association.target, association.lag)
            if key in self._expectations:
                continue
            successes = association.joint_occurrences
            misses = max(0, association.source_occurrences - successes)
            total = successes + misses
            self._expectations[key] = TemporalExpectation(
                association.source, association.target, association.lag, total,
                successes, misses, 0, successes / total if total else 0.0,
                ExpectationStatus.ACTIVE, ticks[-1], ticks[-1], event_ids)
        return self.expectations

    def observe_frame(self, signals: tuple[SensorySignalObservation, ...], *, event_id: str) -> tuple[TemporalExpectation, ...]:
        """Test pending predictions, then schedule predictions triggered by this frame."""
        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("event_id must be non-empty")
        if event_id in self._seen_event_ids:
            raise ValueError("event_id has already been observed")
        if not isinstance(signals, tuple) or not signals:
            raise ValueError("signals must be a non-empty tuple")
        if any(not isinstance(item, SensorySignalObservation) for item in signals):
            raise TypeError("signals must contain SensorySignalObservation values")
        ticks = {item.source_tick for item in signals}
        if len(ticks) != 1:
            raise ValueError("one frame must contain exactly one source tick")
        tick = next(iter(ticks))
        if self._last_tick is not None and tick <= self._last_tick:
            raise ValueError("frames must have strictly increasing ticks")
        frame: dict[SignalKey, bool] = {}
        for item in signals:
            key = (item.modality, item.channel, item.location)
            if key in frame:
                raise ValueError("duplicate signal key in frame")
            frame[key] = item.activation >= 0.1

        due_ticks = sorted(due for due in self._pending if due <= tick)
        for due_tick in due_ticks:
            for key, _trigger_event_id in self._pending.pop(due_tick):
                expectation = self._expectations[key]
                if due_tick < tick or expectation.target not in frame:
                    updated = self._revise(expectation, tick, unobserved=1)
                elif frame[expectation.target]:
                    updated = self._revise(expectation, tick, success=1)
                else:
                    updated = self._revise(expectation, tick, miss=1)
                self._expectations[key] = updated

        self._seen_event_ids.add(event_id)
        self._last_tick = tick
        for key, expectation in tuple(self._expectations.items()):
            if frame.get(expectation.source) is True:
                if expectation.lag == 0:
                    if expectation.target not in frame:
                        updated = self._revise(expectation, tick, unobserved=1)
                    elif frame[expectation.target]:
                        updated = self._revise(expectation, tick, success=1)
                    else:
                        updated = self._revise(expectation, tick, miss=1)
                    self._expectations[key] = updated
                else:
                    self._pending.setdefault(tick + expectation.lag, []).append((key, event_id))
        return self.expectations

    def _revise(self, item: TemporalExpectation, tick: int, *, success: int = 0,
                miss: int = 0, unobserved: int = 0) -> TemporalExpectation:
        successes, misses = item.successes + success, item.misses + miss
        total = successes + misses
        confidence = successes / total if total else 0.0
        return TemporalExpectation(
            item.source, item.target, item.lag, item.support + success + miss,
            successes, misses, item.unobserved + unobserved, confidence,
            ExpectationStatus.WEAKENED if total and confidence < self.weaken_below else ExpectationStatus.ACTIVE,
            item.created_tick, tick, item.source_event_ids)
