"""Experimental cellular mechanotransduction and local signal propagation.

This is a deliberately small computational abstraction, not a molecularly
calibrated cell model. External mechanics are converted at a receptor membrane;
neighboring cells receive attenuated signals through explicit connections.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Iterable


def _finite_nonnegative(name: str, value: float) -> float:
    value = float(value)
    if not isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and non-negative")
    return value


@dataclass(frozen=True)
class MechanicalStimulus:
    """Local membrane deformation proxy delivered by tissue mechanics."""
    strain: float
    duration_ms: float

    def __post_init__(self) -> None:
        _finite_nonnegative("strain", self.strain)
        _finite_nonnegative("duration_ms", self.duration_ms)


@dataclass(frozen=True)
class ReceptorResponse:
    cell_id: str
    channel_activation: float
    receptor_signal: float


@dataclass(frozen=True)
class IntercellularSignal:
    source_cell: str
    target_cell: str
    amplitude: float
    path: tuple[str, ...]


@dataclass
class MechanosensitiveCell:
    """A thresholded mechanosensitive transducer abstraction.

    threshold and gain are experimental model parameters, not human
    physiological constants. Duration is retained as stimulus metadata but
    is not assigned a biological time-response curve in this prototype.
    """
    cell_id: str
    threshold: float
    gain: float = 1.0

    def __post_init__(self) -> None:
        if not isinstance(self.cell_id, str) or not self.cell_id.strip():
            raise ValueError("cell_id must be non-empty")
        self.threshold = _finite_nonnegative("threshold", self.threshold)
        self.gain = _finite_nonnegative("gain", self.gain)

    def transduce(self, stimulus: MechanicalStimulus) -> ReceptorResponse:
        if not isinstance(stimulus, MechanicalStimulus):
            raise TypeError("stimulus must be MechanicalStimulus")
        excess = max(0.0, stimulus.strain - self.threshold)
        activation = min(1.0, excess * self.gain)
        return ReceptorResponse(self.cell_id, activation, activation)


class CellSignalNetwork:
    """Propagate receptor signals over explicit cell-to-cell connections.

    Each undirected edge has a transmission factor in [0, 1]. Propagation is
    one hop per call, making signal travel and attenuation observable rather
    than instantaneous or globally shared.
    """

    def __init__(self, connections: Iterable[tuple[str, str, float]]) -> None:
        self._neighbors: dict[str, list[tuple[str, float]]] = {}
        for left, right, transmission in connections:
            if not left or not right or left == right:
                raise ValueError("connections require two distinct cell IDs")
            factor = float(transmission)
            if not isfinite(factor) or not 0.0 <= factor <= 1.0:
                raise ValueError("transmission must be in [0, 1]")
            self._neighbors.setdefault(left, []).append((right, factor))
            self._neighbors.setdefault(right, []).append((left, factor))

    def propagate(self, response: ReceptorResponse) -> tuple[IntercellularSignal, ...]:
        if not isinstance(response, ReceptorResponse):
            raise TypeError("response must be ReceptorResponse")
        return tuple(
            IntercellularSignal(
                response.cell_id, target, response.receptor_signal * factor,
                (response.cell_id, target),
            )
            for target, factor in self._neighbors.get(response.cell_id, ())
            if response.receptor_signal * factor > 0.0
        )
