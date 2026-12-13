"""Experience-derived, revisable expectations over ledger-backed sensory signals."""
from __future__ import annotations
import json
from dataclasses import dataclass
from enum import Enum
from nca.episode_memory import EpisodeEventType, EpisodeLedger
from nca.sensory_signal_bridge import SensorySignalObservation
from nca.temporal_signal_association import SignalKey, TemporalRelation, TemporalSignalAssociationLearner


class ExpectationStatus(str, Enum):
    ACTIVE = "ACTIVE"
    WEAKENED = "WEAKENED"


class TemporalEvidenceFreshness(str, Enum):
    CURRENT = "CURRENT"
    STALE = "STALE"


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
    last_evidence_tick: int
    recent_outcomes: tuple[tuple[int, bool], ...]


class TemporalExpectationMemory:
    """Statistical expectations with explicit sensory-event provenance."""
    SCHEMA_VERSION = 2

    def __init__(self, *, minimum_support: int = 2, weaken_below: float = 0.5, freshness_window_ticks: int = 20) -> None:
        if not isinstance(minimum_support, int) or isinstance(minimum_support, bool) or minimum_support < 1:
            raise ValueError("minimum_support must be a positive integer")
        if isinstance(weaken_below, bool) or not 0.0 <= float(weaken_below) <= 1.0:
            raise ValueError("weaken_below must be in [0, 1]")
        if not isinstance(freshness_window_ticks, int) or isinstance(freshness_window_ticks, bool) or freshness_window_ticks < 1:
            raise ValueError("freshness_window_ticks must be a positive integer")
        self.minimum_support = minimum_support
        self.weaken_below = float(weaken_below)
        self.freshness_window_ticks = freshness_window_ticks
        self._expectations: dict[tuple[SignalKey, SignalKey, int], TemporalExpectation] = {}
        self._seen_event_ids: set[str] = set()
        self._pending: dict[int, list[tuple[tuple[SignalKey, SignalKey, int], str]]] = {}
        self._last_tick: int | None = None

    @property
    def expectations(self) -> tuple[TemporalExpectation, ...]:
        return tuple(self._expectations[key] for key in sorted(self._expectations))

    def learn_from(
        self, learner: TemporalSignalAssociationLearner, *,
        ledger: EpisodeLedger | None = None,
        frame_event_ids: dict[int, str] | None = None,
    ) -> tuple[TemporalExpectation, ...]:
        """Create expectations from repeated associations; optionally bind exact ledger events."""
        if not isinstance(learner, TemporalSignalAssociationLearner):
            raise TypeError("learner must be a TemporalSignalAssociationLearner")
        ticks = learner.observed_ticks
        if not ticks:
            return self.expectations
        if (ledger is None) != (frame_event_ids is None):
            raise ValueError("ledger and frame_event_ids must be supplied together")
        source_ids: tuple[str, ...] = ()
        if ledger is not None and frame_event_ids is not None:
            if not isinstance(ledger, EpisodeLedger) or not isinstance(frame_event_ids, dict):
                raise TypeError("ledger/frame_event_ids have invalid types")
            if set(frame_event_ids) != set(ticks):
                raise ValueError("frame_event_ids must map every learner tick exactly once")
            validated = []
            for tick in ticks:
                event_id = frame_event_ids[tick]
                event = ledger.get(event_id)
                if event.event_type is not EpisodeEventType.SENSORY_SIGNAL:
                    raise ValueError("expectation provenance must reference sensory signal events")
                if event.payload.get("source_tick") != tick:
                    raise ValueError("ledger sensory event tick does not match learner frame")
                validated.append(event_id)
            source_ids = tuple(validated)
        for association in learner.associations():
            if association.relation not in (
                TemporalRelation.SIMULTANEOUS_ASSOCIATION, TemporalRelation.PRECEDES_ASSOCIATION
            ) or association.source_occurrences < self.minimum_support:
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
                ExpectationStatus.ACTIVE, ticks[-1], ticks[-1], source_ids,
                ticks[-1], (),
            )
        if self._last_tick is None:
            self._last_tick = ticks[-1]
        return self.expectations

    def freshness(self, expectation: TemporalExpectation) -> TemporalEvidenceFreshness:
        """Freshness is based on recent observed outcomes, not elapsed wall-clock time."""
        if expectation not in self.expectations:
            raise ValueError("expectation does not belong to this memory")
        if self._last_tick is None or self._last_tick - expectation.last_evidence_tick > self.freshness_window_ticks:
            return TemporalEvidenceFreshness.STALE
        return TemporalEvidenceFreshness.CURRENT

    def recent_counts(self, expectation: TemporalExpectation) -> tuple[int, int]:
        """Return recent (successes, misses), excluding outcomes outside the current tick window."""
        if expectation not in self.expectations:
            raise ValueError("expectation does not belong to this memory")
        if self._last_tick is None:
            return (0, 0)
        recent = ((at, outcome) for at, outcome in expectation.recent_outcomes
                  if self._last_tick - at <= self.freshness_window_ticks)
        outcomes = tuple(recent)
        return (
            sum(1 for _, outcome in outcomes if outcome),
            sum(1 for _, outcome in outcomes if not outcome),
        )

    def observe_frame(
        self, signals: tuple[SensorySignalObservation, ...], *, event_id: str
    ) -> tuple[TemporalExpectation, ...]:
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

        for due_tick in sorted(due for due in self._pending if due <= tick):
            for key, _trigger_event_id in self._pending.pop(due_tick):
                expectation = self._expectations[key]
                if due_tick < tick or expectation.target not in frame:
                    updated = self._revise(expectation, tick, unobserved=1, evidence_event_ids=(_trigger_event_id, event_id))
                elif frame[expectation.target]:
                    updated = self._revise(expectation, tick, success=1, evidence_event_ids=(_trigger_event_id, event_id))
                else:
                    updated = self._revise(expectation, tick, miss=1, evidence_event_ids=(_trigger_event_id, event_id))
                self._expectations[key] = updated

        self._seen_event_ids.add(event_id)
        self._last_tick = tick
        for key, expectation in tuple(self._expectations.items()):
            if frame.get(expectation.source) is True:
                if expectation.lag == 0:
                    if expectation.target not in frame:
                        updated = self._revise(expectation, tick, unobserved=1, evidence_event_ids=(event_id,))
                    elif frame[expectation.target]:
                        updated = self._revise(expectation, tick, success=1, evidence_event_ids=(event_id,))
                    else:
                        updated = self._revise(expectation, tick, miss=1, evidence_event_ids=(event_id,))
                    self._expectations[key] = updated
                else:
                    self._pending.setdefault(tick + expectation.lag, []).append((key, event_id))
        return self.expectations

    def observe_ledger_event(self, ledger: EpisodeLedger, event_id: str) -> tuple[TemporalExpectation, ...]:
        """Replay one recorded sensory event without caller-reconstructed signal values."""
        if not isinstance(ledger, EpisodeLedger):
            raise TypeError("ledger must be an EpisodeLedger")
        event = ledger.get(event_id)
        if event.event_type is not EpisodeEventType.SENSORY_SIGNAL:
            raise ValueError("event must be a sensory signal event")
        rows = event.payload.get("signals")
        if not isinstance(rows, list):
            raise ValueError("sensory event payload has no signals list")
        signals = tuple(SensorySignalObservation(
            source_tick=row["source_tick"], modality=row["modality"], channel=row["channel"],
            location=tuple(row["location"]), activation=row["activation"],
        ) for row in rows)
        return self.observe_frame(signals, event_id=event.event_id)

    def _revise(self, item: TemporalExpectation, tick: int, *, success: int = 0,
                miss: int = 0, unobserved: int = 0,
                evidence_event_ids: tuple[str, ...] = ()) -> TemporalExpectation:
        successes, misses = item.successes + success, item.misses + miss
        total = successes + misses
        confidence = successes / total if total else 0.0
        outcomes = item.recent_outcomes
        if success or miss:
            outcomes = outcomes + ((tick, bool(success)),)
        outcomes = tuple((at, result) for at, result in outcomes
                         if tick - at <= self.freshness_window_ticks)
        last_evidence_tick = tick if success or miss else item.last_evidence_tick
        return TemporalExpectation(
            item.source, item.target, item.lag, item.support + success + miss,
            successes, misses, item.unobserved + unobserved, confidence,
            ExpectationStatus.WEAKENED if total and confidence < self.weaken_below else ExpectationStatus.ACTIVE,
            item.created_tick, tick, tuple(dict.fromkeys(item.source_event_ids + evidence_event_ids)),
            last_evidence_tick, outcomes,
        )

    @staticmethod
    def _key_to_json(key: SignalKey) -> list:
        return [key[0], key[1], list(key[2])]

    @staticmethod
    def _key_from_json(value: object) -> SignalKey:
        if (not isinstance(value, list) or len(value) != 3 or
                not isinstance(value[0], str) or not isinstance(value[1], str) or
                not isinstance(value[2], list) or len(value[2]) != 2):
            raise ValueError("invalid signal key in expectation memory")
        return (value[0], value[1], (float(value[2][0]), float(value[2][1])))

    def to_json(self) -> str:
        rows = []
        for item in self.expectations:
            rows.append({
                "source": self._key_to_json(item.source), "target": self._key_to_json(item.target),
                "lag": item.lag, "support": item.support, "successes": item.successes,
                "misses": item.misses, "unobserved": item.unobserved,
                "confidence": item.confidence, "status": item.status.value,
                "created_tick": item.created_tick, "last_updated_tick": item.last_updated_tick,
                "source_event_ids": list(item.source_event_ids),
                "last_evidence_tick": item.last_evidence_tick,
                "recent_outcomes": [[tick, outcome] for tick, outcome in item.recent_outcomes],
            })
        pending = []
        for tick in sorted(self._pending):
            for key, trigger_id in self._pending[tick]:
                pending.append({"tick": tick, "key": [self._key_to_json(key[0]), self._key_to_json(key[1]), key[2]],
                                "trigger_event_id": trigger_id})
        return json.dumps({
            "schema_version": self.SCHEMA_VERSION, "minimum_support": self.minimum_support,
            "weaken_below": self.weaken_below, "freshness_window_ticks": self.freshness_window_ticks,
            "last_tick": self._last_tick,
            "seen_event_ids": sorted(self._seen_event_ids), "expectations": rows, "pending": pending,
        }, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)

    @classmethod
    def from_json(cls, content: str) -> "TemporalExpectationMemory":
        try:
            data = json.loads(content)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("invalid temporal expectation JSON") from exc
        if not isinstance(data, dict) or data.get("schema_version") != cls.SCHEMA_VERSION:
            raise ValueError("unsupported temporal expectation schema")
        memory = cls(minimum_support=data.get("minimum_support"), weaken_below=data.get("weaken_below"),
                     freshness_window_ticks=data.get("freshness_window_ticks"))
        seen = data.get("seen_event_ids")
        rows = data.get("expectations")
        pending = data.get("pending")
        if not isinstance(seen, list) or len(seen) != len(set(seen)) or any(not isinstance(x, str) or not x for x in seen):
            raise ValueError("invalid seen_event_ids")
        if not isinstance(rows, list) or not isinstance(pending, list):
            raise ValueError("expectations and pending must be lists")
        memory._seen_event_ids = set(seen)
        memory._last_tick = data.get("last_tick")
        if memory._last_tick is not None and (not isinstance(memory._last_tick, int) or memory._last_tick < 0):
            raise ValueError("invalid last_tick")
        for row in rows:
            source, target = cls._key_from_json(row.get("source")), cls._key_from_json(row.get("target"))
            key = (source, target, row.get("lag"))
            if key in memory._expectations:
                raise ValueError("duplicate expectation key")
            ids = row.get("source_event_ids")
            if not isinstance(ids, list) or any(not isinstance(x, str) or not x for x in ids) or len(ids) != len(set(ids)):
                raise ValueError("invalid source_event_ids")
            item = TemporalExpectation(
                source, target, row["lag"], row["support"], row["successes"], row["misses"],
                row["unobserved"], row["confidence"], ExpectationStatus(row["status"]),
                row["created_tick"], row["last_updated_tick"], tuple(ids),
                row["last_evidence_tick"],
                tuple((entry[0], entry[1]) for entry in row["recent_outcomes"]))
            if (not isinstance(item.lag, int) or item.lag < 0 or
                    any(not isinstance(x, int) or x < 0 for x in
                        (item.support, item.successes, item.misses, item.unobserved,
                         item.created_tick, item.last_updated_tick, item.last_evidence_tick)) or
                    any(not isinstance(entry, tuple) or len(entry) != 2 or
                        not isinstance(entry[0], int) or entry[0] < 0 or
                        not isinstance(entry[1], bool) for entry in item.recent_outcomes) or
                    any(item.last_updated_tick - at > memory.freshness_window_ticks
                        for at, _ in item.recent_outcomes) or
                    item.support != item.successes + item.misses or
                    not 0.0 <= float(item.confidence) <= 1.0):
                raise ValueError("invalid temporal expectation counters")
            memory._expectations[key] = item
        for row in pending:
            key_row = row.get("key")
            if not isinstance(key_row, list) or len(key_row) != 3:
                raise ValueError("invalid pending expectation key")
            key = (cls._key_from_json(key_row[0]), cls._key_from_json(key_row[1]), key_row[2])
            if key not in memory._expectations:
                raise ValueError("pending item references unknown expectation")
            tick, trigger_id = row.get("tick"), row.get("trigger_event_id")
            if not isinstance(tick, int) or tick < 0 or not isinstance(trigger_id, str) or not trigger_id:
                raise ValueError("invalid pending prediction")
            memory._pending.setdefault(tick, []).append((key, trigger_id))
        return memory
