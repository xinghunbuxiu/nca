"""Discrete-time propagation and spatially resolved tactile signal history.

A tick is an ordering unit, not a calibrated millisecond or a claim about
axonal conduction velocity. Each input stimulus has a caller-supplied unique
identity. A propagated event is identified by (stimulus_event_id, path).
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Iterable


@dataclass(frozen=True)
class TemporalSignal:
    stimulus_event_id: str
    source_cell: str
    target_cell: str
    amplitude: float
    path: tuple[str, ...]

    @property
    def propagation_id(self) -> tuple[str, tuple[str, ...]]:
        """Stable identity of this stimulus along this particular path."""
        return self.stimulus_event_id, self.path


@dataclass(frozen=True)
class CellActivity:
    cell_id: str
    amplitude: float
    event_count: int
    stimulus_count: int


@dataclass(frozen=True)
class TemporalSignalFrame:
    tick: int
    activity: tuple[CellActivity, ...]
    delivered: tuple[TemporalSignal, ...]


class TemporalCellSignalNetwork:
    """One-edge-per-tick propagation with event-level provenance.

    Inputs are (stimulus_event_id, cell_id, amplitude) triples. IDs must be
    non-empty and globally unique within this network instance. Every branch
    keeps its stimulus identity; its path distinguishes propagation branches.
    CellActivity is only a derived per-cell summary: event_count counts path
    arrivals, stimulus_count counts distinct originating stimuli, and
    amplitude is the bounded sum of arrival amplitudes.
    """

    def __init__(self, connections: Iterable[tuple[str, str, float]]) -> None:
        self._neighbors: dict[str, list[tuple[str, float]]] = {}
        for left, right, transmission in connections:
            if (not isinstance(left, str) or not left.strip()
                    or not isinstance(right, str) or not right.strip()
                    or left == right):
                raise ValueError("connections require two distinct non-empty cell IDs")
            factor = float(transmission)
            if not isfinite(factor) or not 0.0 <= factor <= 1.0:
                raise ValueError("transmission must be finite and in [0, 1]")
            self._neighbors.setdefault(left, []).append((right, factor))
            self._neighbors.setdefault(right, []).append((left, factor))
        self._pending: dict[int, list[TemporalSignal]] = {}
        self._tick = 0
        self._seen_stimulus_event_ids: set[str] = set()
        self._history: dict[str, list[float]] = {
            cell_id: [] for cell_id in self._neighbors
        }

    @property
    def tick(self) -> int:
        return self._tick

    def history(self, cell_id: str) -> tuple[float, ...]:
        """Return the bounded per-tick activity trace recorded so far."""
        return tuple(self._history.get(cell_id, ()))

    def advance(
        self, stimuli: Iterable[tuple[str, str, float]] = ()
    ) -> TemporalSignalFrame:
        """Advance exactly one abstract tick.

        Each stimulus is (unique_event_id, source_cell_id, amplitude). Reusing
        an event ID, including at a later tick, is rejected rather than
        silently merging two physically distinct stimulus occurrences.
        """
        incoming: list[tuple[str, str, float]] = []
        batch_ids: set[str] = set()
        for stimulus_event_id, cell_id, raw_amplitude in stimuli:
            if not isinstance(stimulus_event_id, str) or not stimulus_event_id.strip():
                raise ValueError("stimulus_event_id must be a non-empty string")
            if stimulus_event_id in self._seen_stimulus_event_ids or stimulus_event_id in batch_ids:
                raise ValueError("stimulus_event_id must be unique within the network")
            if not isinstance(cell_id, str) or not cell_id.strip():
                raise ValueError("stimulus cell_id must be non-empty")
            amplitude = float(raw_amplitude)
            if not isfinite(amplitude) or not 0.0 <= amplitude <= 1.0:
                raise ValueError("stimulus amplitude must be finite and in [0, 1]")
            batch_ids.add(stimulus_event_id)
            incoming.append((stimulus_event_id, cell_id, amplitude))

        # Validate the complete batch before reserving IDs or mutating pending work.
        # Validate the complete batch before consuming pending deliveries.
        current: list[TemporalSignal] = list(self._pending.pop(self._tick, ()))
        self._seen_stimulus_event_ids.update(batch_ids)
        for stimulus_event_id, cell_id, amplitude in incoming:
            self._history.setdefault(cell_id, [])
            if amplitude > 0.0:
                current.append(TemporalSignal(
                    stimulus_event_id, cell_id, cell_id, amplitude, (cell_id,)
                ))

        by_cell: dict[str, list[TemporalSignal]] = {}
        for event in current:
            by_cell.setdefault(event.target_cell, []).append(event)

        activities = tuple(
            CellActivity(
                cell_id=cell_id,
                amplitude=min(1.0, sum(event.amplitude for event in events)),
                event_count=len(events),
                stimulus_count=len({event.stimulus_event_id for event in events}),
            )
            for cell_id, events in sorted(by_cell.items())
        )

        next_tick = self._tick + 1
        for event in current:
            for neighbor, factor in self._neighbors.get(event.target_cell, ()):
                if neighbor in event.path:
                    continue
                amplitude = event.amplitude * factor
                if amplitude <= 0.0:
                    continue
                self._pending.setdefault(next_tick, []).append(TemporalSignal(
                    event.stimulus_event_id,
                    event.source_cell,
                    neighbor,
                    amplitude,
                    event.path + (neighbor,),
                ))

        for cell_id in self._history:
            self._history[cell_id].append(min(
                1.0, sum(event.amplitude for event in by_cell.get(cell_id, ()))
            ))
        self._tick = next_tick
        return TemporalSignalFrame(self._tick - 1, activities, tuple(current))
