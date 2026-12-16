"""Cue-dependent episodic accessibility without destructive forgetting.

The ledger remains the durable history. This module models only how readily
stored episodes can be retrieved under a current cue.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from typing import Iterable

from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource


@dataclass(frozen=True)
class MemoryTrace:
    event_id: str
    cue_signature: tuple[str, ...]
    encoding_tick: int
    encoding_strength: float
    retrieval_count: int = 0
    last_retrieval_tick: int | None = None


@dataclass(frozen=True)
class AssociativeMemoryCandidate:
    event_id: str
    activation: float
    accessibility: float
    retrieval_score: float
    cue_path: tuple[str, ...]
    association_event_ids: tuple[str, ...]


@dataclass(frozen=True)
class MemoryCandidate:
    event_id: str
    accessibility: float
    cue_similarity: float
    retrieval_score: float


class CognitiveTime:
    """Ledger-backed monotonic clock; ticks are abstract model steps, not wall time."""

    UNIT = "MODEL_STEP"

    def __init__(self, ledger: EpisodeLedger) -> None:
        if not isinstance(ledger, EpisodeLedger):
            raise TypeError("ledger must be an EpisodeLedger")
        self.ledger = ledger

    @property
    def current_tick(self) -> int:
        tick = 0
        for event in self.ledger.events:
            if event.event_type is not EpisodeEventType.COGNITIVE_TIME_ADVANCED:
                continue
            payload = event.payload
            steps = payload.get("steps")
            next_tick = payload.get("tick")
            if (payload.get("unit") != self.UNIT
                    or payload.get("previous_tick") != tick
                    or not isinstance(steps, int) or isinstance(steps, bool) or steps <= 0
                    or not isinstance(next_tick, int) or isinstance(next_tick, bool)
                    or next_tick != tick + steps):
                raise ValueError(f"{event.event_id}: invalid cognitive time transition")
            tick = next_tick
        return tick

    def advance(self, steps: int = 1):
        """Advance by explicit abstract model steps; never infer elapsed wall time."""
        if not isinstance(steps, int) or isinstance(steps, bool) or steps <= 0:
            raise ValueError("steps must be a positive integer")
        previous_tick = self.current_tick
        tick = previous_tick + steps
        return self.ledger.append(
            event_id=f"cognitive-time:{tick}",
            event_type=EpisodeEventType.COGNITIVE_TIME_ADVANCED,
            source=EvidenceSource.SYSTEM_ACTION,
            payload={
                "previous_tick": previous_tick,
                "tick": tick,
                "steps": steps,
                "unit": self.UNIT,
            },
        )


class MemoryAccessibility:
    """A reversible retrieval layer over an append-only episode ledger."""

    SCHEMA_VERSION = 1

    def __init__(
        self, ledger: EpisodeLedger, *, decay_rate: float = 0.02,
        rehearsal_gain: float = 0.15,
    ) -> None:
        if not isinstance(ledger, EpisodeLedger):
            raise TypeError("ledger must be an EpisodeLedger")
        if not math.isfinite(decay_rate) or decay_rate < 0:
            raise ValueError("decay_rate must be finite and non-negative")
        if not math.isfinite(rehearsal_gain) or rehearsal_gain < 0:
            raise ValueError("rehearsal_gain must be finite and non-negative")
        self.ledger = ledger
        self.decay_rate = float(decay_rate)
        self.rehearsal_gain = float(rehearsal_gain)
        self._traces: dict[str, MemoryTrace] = {}

    @property
    def traces(self) -> tuple[MemoryTrace, ...]:
        return tuple(self._traces.values())

    @staticmethod
    def _tick(value: int, name: str) -> None:
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError(f"{name} must be a non-negative integer")

    @staticmethod
    def _cues(values: Iterable[str]) -> tuple[str, ...]:
        if isinstance(values, (str, bytes)):
            raise TypeError("cue_signature must be an iterable of distinct strings, not a string")
        cues = tuple(values)
        if not cues or any(not isinstance(x, str) or not x.strip() for x in cues):
            raise ValueError("cue_signature must contain non-empty strings")
        if len(cues) != len(set(cues)):
            raise ValueError("cue_signature values must be unique")
        return cues

    def encode(
        self, event_id: str, *, cue_signature: Iterable[str], tick: int,
        encoding_strength: float,
    ) -> MemoryTrace:
        self._tick(tick, "tick")
        cues = self._cues(cue_signature)
        if event_id not in {event.event_id for event in self.ledger.events}:
            raise KeyError(f"unknown episode event: {event_id}")
        if event_id in self._traces:
            raise ValueError(f"episode already has a memory trace: {event_id}")
        if not math.isfinite(encoding_strength) or not 0 <= encoding_strength <= 1:
            raise ValueError("encoding_strength must be between 0 and 1")
        trace = MemoryTrace(event_id, cues, tick, float(encoding_strength))
        self._traces[event_id] = trace
        return trace

    def accessibility(self, event_id: str, *, tick: int) -> float:
        self._tick(tick, "tick")
        trace = self._traces[event_id]
        if tick < trace.encoding_tick:
            raise ValueError("tick cannot precede memory encoding")
        age = tick - trace.encoding_tick
        decay = math.exp(-self.decay_rate * age)
        rehearsal = 1.0 - math.exp(-self.rehearsal_gain * trace.retrieval_count)
        return min(1.0, trace.encoding_strength * decay + rehearsal * (1.0 - trace.encoding_strength * decay))

    def retrieve(
        self, cue_signature: Iterable[str], *, tick: int, cue_strength: float = 1.0,
        limit: int = 5, minimum_score: float = 0.0,
    ) -> tuple[MemoryCandidate, ...]:
        self._tick(tick, "tick")
        cues = set(self._cues(cue_signature))
        if not math.isfinite(cue_strength) or not 0 <= cue_strength <= 1:
            raise ValueError("cue_strength must be between 0 and 1")
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("limit must be a positive integer")
        if not math.isfinite(minimum_score) or not 0 <= minimum_score <= 1:
            raise ValueError("minimum_score must be between 0 and 1")
        candidates = []
        for trace in self._traces.values():
            if tick < trace.encoding_tick:
                raise ValueError("tick cannot precede an encoded memory")
            similarity = len(cues.intersection(trace.cue_signature)) / len(cues.union(trace.cue_signature))
            if similarity == 0:
                continue
            access = self.accessibility(trace.event_id, tick=tick)
            score = similarity * (access + cue_strength * (1.0 - access))
            if score >= minimum_score:
                candidates.append(MemoryCandidate(trace.event_id, access, similarity, score))
        candidates.sort(key=lambda item: (-item.retrieval_score, -item.accessibility, item.event_id))
        return tuple(candidates[:limit])

    def recall(self, event_id: str, *, tick: int, cue_signature: Iterable[str],
               cue_strength: float = 1.0) -> MemoryTrace:
        self._tick(tick, "tick")
        cues = self._cues(cue_signature)
        trace = self._traces[event_id]
        if tick < trace.encoding_tick or (trace.last_retrieval_tick is not None and tick < trace.last_retrieval_tick):
            raise ValueError("retrieval ticks must not precede encoding or prior retrieval")
        overlap = set(cues).intersection(trace.cue_signature)
        if not overlap:
            raise ValueError("retrieval cue does not match this memory")
        if not math.isfinite(cue_strength) or not 0 <= cue_strength <= 1:
            raise ValueError("cue_strength must be between 0 and 1")
        before = self.accessibility(event_id, tick=tick)
        event = self.ledger.append(
            event_id=f"memory-retrieval:{event_id}:{trace.retrieval_count + 1}",
            event_type=EpisodeEventType.MEMORY_RETRIEVAL,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={
                "retrieved_event_id": event_id,
                "cue_signature": list(cues),
                "cue_strength": float(cue_strength),
                "accessibility_before_retrieval": before,
                "retrieval_count": trace.retrieval_count + 1,
                "tick": tick,
                "retrieval_mode": "DIRECT",
            },
            parent_event_ids=(event_id,),
        )
        updated = MemoryTrace(
            trace.event_id, trace.cue_signature, trace.encoding_tick,
            trace.encoding_strength, trace.retrieval_count + 1, tick,
        )
        self._traces[event_id] = updated
        return updated


    def record_associative_retrieval(
        self, candidate: AssociativeMemoryCandidate, *, tick: int,
        cue_signature: Iterable[str], cue_strength: float = 1.0,
    ) -> str:
        """Append a traceable retrieval event for a candidate found by cue spreading."""
        self._tick(tick, "tick")
        cues = self._cues(cue_signature)
        if not math.isfinite(cue_strength) or not 0 <= cue_strength <= 1:
            raise ValueError("cue_strength must be between 0 and 1")
        trace = self._traces[candidate.event_id]
        if tick < trace.encoding_tick or (
            trace.last_retrieval_tick is not None and tick < trace.last_retrieval_tick
        ):
            raise ValueError("retrieval ticks must not precede encoding or prior retrieval")
        retrieval_count = trace.retrieval_count + 1
        parents = tuple(sorted(set((candidate.event_id, *candidate.association_event_ids))))
        event = self.ledger.append(
            event_id=f"memory-retrieval:{candidate.event_id}:{retrieval_count}",
            event_type=EpisodeEventType.MEMORY_RETRIEVAL,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={
                "retrieved_event_id": candidate.event_id,
                "cue_signature": list(cues),
                "cue_strength": float(cue_strength),
                "tick": tick,
                "retrieval_mode": "ASSOCIATIVE",
                "retrieval_count": retrieval_count,
                "accessibility_before_retrieval": self.accessibility(candidate.event_id, tick=tick),
                "activation": candidate.activation,
                "retrieval_score": candidate.retrieval_score,
                "cue_path": list(candidate.cue_path),
                "association_event_ids": list(candidate.association_event_ids),
            },
            parent_event_ids=parents,
        )
        self._traces[candidate.event_id] = MemoryTrace(
            trace.event_id, trace.cue_signature, trace.encoding_tick,
            trace.encoding_strength, retrieval_count, tick,
        )
        return event.event_id

    def restore_event(self, event) -> None:
        """Rebuild encoding and retrieval state from append-only ledger events."""
        if event.event_type is EpisodeEventType.MEMORY_ENCODING:
            payload = event.payload
            self.encode(
                payload["memory_event_id"],
                cue_signature=payload["cue_signature"],
                tick=payload["encoding_tick"],
                encoding_strength=payload["encoding_strength"],
            )
            return
        if event.event_type is not EpisodeEventType.MEMORY_RETRIEVAL:
            raise ValueError("restore_event accepts only memory encoding/retrieval events")
        payload = event.payload
        event_id = payload.get("retrieved_event_id")
        trace = self._traces[event_id]
        tick = payload.get("tick")
        retrieval_count = payload.get("retrieval_count")
        self._tick(tick, "tick")
        if (not isinstance(retrieval_count, int) or isinstance(retrieval_count, bool)
                or retrieval_count != trace.retrieval_count + 1
                or tick < trace.encoding_tick
                or (trace.last_retrieval_tick is not None and tick < trace.last_retrieval_tick)):
            raise ValueError("invalid or out-of-order memory retrieval event")
        self._traces[event_id] = MemoryTrace(
            trace.event_id, trace.cue_signature, trace.encoding_tick,
            trace.encoding_strength, retrieval_count, tick,
        )


    def retrieve_associative(
        self, cue_signature: Iterable[str], *, tick: int, cue_strength: float = 1.0,
        max_hops: int = 2, spread_factor: float = 0.65,
        minimum_activation: float = 0.1, limit: int = 5,
    ) -> tuple[AssociativeMemoryCandidate, ...]:
        """Spread activation through cues co-experienced in recorded episodes.

        Edges are derived from each trace's unique cue set. They are associative
        links only: they do not imply causation, semantic similarity, or truth.
        """
        self._tick(tick, "tick")
        seeds = self._cues(cue_signature)
        if not math.isfinite(cue_strength) or not 0 <= cue_strength <= 1:
            raise ValueError("cue_strength must be between 0 and 1")
        if not isinstance(max_hops, int) or isinstance(max_hops, bool) or not 0 <= max_hops <= 8:
            raise ValueError("max_hops must be an integer between 0 and 8")
        if not math.isfinite(spread_factor) or not 0 <= spread_factor <= 1:
            raise ValueError("spread_factor must be between 0 and 1")
        if not math.isfinite(minimum_activation) or not 0 <= minimum_activation <= 1:
            raise ValueError("minimum_activation must be between 0 and 1")
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("limit must be a positive integer")

        # Each co-occurrence edge retains the episode(s) that actually supplied it.
        adjacency: dict[str, dict[str, set[str]]] = {}
        for trace in self._traces.values():
            for index, left in enumerate(trace.cue_signature):
                for right in trace.cue_signature[index + 1:]:
                    adjacency.setdefault(left, {}).setdefault(right, set()).add(trace.event_id)
                    adjacency.setdefault(right, {}).setdefault(left, set()).add(trace.event_id)

        activations: dict[str, float] = {}
        paths: dict[str, tuple[str, ...]] = {}
        path_sources: dict[str, tuple[str, ...]] = {}
        frontier: list[tuple[str, float, int]] = []
        for cue in seeds:
            activations[cue] = cue_strength
            paths[cue] = (cue,)
            path_sources[cue] = ()
            frontier.append((cue, cue_strength, 0))

        while frontier:
            cue, activation, hops = frontier.pop(0)
            if hops >= max_hops:
                continue
            neighbors = adjacency.get(cue, {})
            for neighbor in sorted(neighbors):
                next_activation = activation * spread_factor
                if next_activation < minimum_activation:
                    continue
                if next_activation <= activations.get(neighbor, -1.0):
                    continue
                activations[neighbor] = next_activation
                paths[neighbor] = paths[cue] + (neighbor,)
                edge_sources = tuple(sorted(neighbors[neighbor]))
                path_sources[neighbor] = tuple(dict.fromkeys(path_sources[cue] + edge_sources))
                frontier.append((neighbor, next_activation, hops + 1))

        candidates: list[AssociativeMemoryCandidate] = []
        for trace in self._traces.values():
            if tick < trace.encoding_tick:
                raise ValueError("tick cannot precede an encoded memory")
            matches = [cue for cue in trace.cue_signature if cue in activations]
            if not matches:
                continue
            target_cue = max(matches, key=lambda cue: (activations[cue], cue))
            activation = activations[target_cue]
            access = self.accessibility(trace.event_id, tick=tick)
            # A bounded heuristic score: activation remains useful for remote,
            # low-accessibility memories without making accessibility irrelevant.
            score = activation * (0.5 + 0.5 * access)
            candidates.append(AssociativeMemoryCandidate(
                event_id=trace.event_id,
                activation=activation,
                accessibility=access,
                retrieval_score=score,
                cue_path=paths[target_cue],
                association_event_ids=path_sources[target_cue],
            ))
        candidates.sort(key=lambda item: (-item.retrieval_score, -item.activation, item.event_id))
        return tuple(candidates[:limit])

    def to_json(self) -> str:
        document = {
            "schema_version": self.SCHEMA_VERSION,
            "decay_rate": self.decay_rate,
            "rehearsal_gain": self.rehearsal_gain,
            "traces": [asdict(item) for item in self._traces.values()],
        }
        return json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)

    @classmethod
    def from_json(cls, content: str, ledger: EpisodeLedger) -> "MemoryAccessibility":
        try:
            data = json.loads(content)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("invalid memory accessibility JSON") from exc
        if not isinstance(data, dict) or data.get("schema_version") != cls.SCHEMA_VERSION:
            raise ValueError("unsupported memory accessibility schema")
        memory = cls(ledger, decay_rate=data.get("decay_rate"), rehearsal_gain=data.get("rehearsal_gain"))
        rows = data.get("traces")
        if not isinstance(rows, list):
            raise ValueError("traces must be a list")
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("each memory trace must be an object")
            trace = MemoryTrace(
                row.get("event_id"), cls._cues(row.get("cue_signature", ())),
                row.get("encoding_tick"), row.get("encoding_strength"),
                row.get("retrieval_count", 0), row.get("last_retrieval_tick"),
            )
            cls._tick(trace.encoding_tick, "encoding_tick")
            if trace.last_retrieval_tick is not None:
                cls._tick(trace.last_retrieval_tick, "last_retrieval_tick")
                if trace.last_retrieval_tick < trace.encoding_tick:
                    raise ValueError("last retrieval cannot precede encoding")
            if (trace.event_id not in {event.event_id for event in ledger.events}
                    or trace.event_id in memory._traces
                    or not isinstance(trace.retrieval_count, int)
                    or isinstance(trace.retrieval_count, bool) or trace.retrieval_count < 0
                    or not isinstance(trace.encoding_strength, (int, float))
                    or isinstance(trace.encoding_strength, bool)
                    or not math.isfinite(trace.encoding_strength)
                    or not 0 <= trace.encoding_strength <= 1):
                raise ValueError("invalid or duplicate memory trace")
            memory._traces[trace.event_id] = trace
        return memory
