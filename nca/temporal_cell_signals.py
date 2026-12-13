"""Discrete-time propagation and spatially resolved tactile signal history.

This is an experimental network abstraction. A tick is an ordering unit, not
a calibrated millisecond and not a claim about axonal conduction velocity.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Iterable


@dataclass(frozen=True)
class TemporalSignal:
    source_cell: str
    target_cell: str
    amplitude: float
    path: tuple[str, ...]


@dataclass(frozen=True)
class CellActivity:
    cell_id: str
    amplitude: float
    event_count: int


@dataclass(frozen=True)
class TemporalSignalFrame:
    tick: int
    activity: tuple[CellActivity, ...]
    delivered: tuple[TemporalSignal, ...]


class TemporalCellSignalNetwork:
    """One-edge-per-tick propagation with attenuation and per-cell history.

    Inputs are (cell_id, amplitude) pairs at the current tick. Signals arriving
    at a cell are forwarded over its explicit edges on the next tick. A signal
    cannot revisit a cell already in its path, preventing cyclic recirculation.
    Distinct paths remain distinct events; amplitudes at a cell are combined
    with a bounded sum for the frame's activity readout.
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
        known_cells = set(self._neighbors)
        self._history: dict[str, list[float]] = {
            cell_id: [] for cell_id in known_cells
        }

    @property
    def tick(self) -> int:
        return self._tick

    def history(self, cell_id: str) -> tuple[float, ...]:
        """Return the bounded per-tick activity trace recorded so far."""
        return tuple(self._history.get(cell_id, ()))

    def advance(
        self, stimuli: Iterable[tuple[str, float]] = ()
    ) -> TemporalSignalFrame:
        """Advance exactly one abstract tick and return activity for that tick."""
        current: list[TemporalSignal] = list(self._pending.pop(self._tick, ()))
        for cell_id, raw_amplitude in stimuli:
            if not isinstance(cell_id, str) or not cell_id.strip():
                raise ValueError("stimulus cell_id must be non-empty")
            amplitude = float(raw_amplitude)
            if not isfinite(amplitude) or not 0.0 <= amplitude <= 1.0:
                raise ValueError("stimulus amplitude must be finite and in [0, 1]")
            self._history.setdefault(cell_id, [])
            if amplitude > 0.0:
                current.append(TemporalSignal(cell_id, cell_id, amplitude, (cell_id,)))

        by_cell: dict[str, list[float]] = {}
        for event in current:
            by_cell.setdefault(event.target_cell, []).append(event.amplitude)

        activities = tuple(
            CellActivity(cell_id, min(1.0, sum(values)), len(values))
            for cell_id, values in sorted(by_cell.items())
        )

        next_tick = self._tick + 1
        for event in current:
            for neighbor, factor in self._neighbors.get(event.target_cell, ()):
                if neighbor in event.path:
                    continue
                amplitude = event.amplitude * factor
                if amplitude <= 0.0:
                    continue
                self._pending.setdefault(next_tick, []).append(
                    TemporalSignal(
                        event.source_cell, neighbor, amplitude,
                        event.path + (neighbor,),
                    )
                )

        for cell_id in by_cell:
            self._history.setdefault(cell_id, [])
        for cell_id in self._history:
            self._history[cell_id].append(min(1.0, sum(by_cell.get(cell_id, ()))))
        self._tick = next_tick
        return TemporalSignalFrame(self._tick - 1, activities, tuple(current))
