"""Experimental state field attached to fixed circular body-material coordinates."""
from __future__ import annotations
from dataclasses import dataclass
from math import atan2, cos, isfinite, pi, sin
from typing import Iterable

@dataclass(frozen=True)
class MaterialCoordinateFrame:
    tick: int
    external_loads: tuple[float, ...]
    internal_states: tuple[float, ...]

class CircularMaterialCoordinate:
    """Map a body-local radial direction to an arc-length material coordinate."""
    def __init__(self, radius: float) -> None:
        value = float(radius)
        if not isfinite(value) or value <= 0.0:
            raise ValueError("radius must be finite and positive")
        self.radius = value
        self.circumference = 2.0 * pi * value

    def from_direction(self, direction: tuple[float, float]) -> float:
        if len(direction) != 2:
            raise ValueError("direction must contain two coordinates")
        x, y = (float(value) for value in direction)
        if not isfinite(x) or not isfinite(y) or (x == 0.0 and y == 0.0):
            raise ValueError("direction must be finite and non-zero")
        return self.radius * (atan2(y, x) % (2.0 * pi))

    def from_world_points(self, body_center: tuple[float, float],
                          contact_proxy: tuple[float, float],
                          *, body_rotation: float = 0.0) -> float:
        """Convert a world-space radial proxy into the body's local frame."""
        if len(body_center) != 2 or len(contact_proxy) != 2:
            raise ValueError("points must contain two coordinates")
        dx = float(contact_proxy[0]) - float(body_center[0])
        dy = float(contact_proxy[1]) - float(body_center[1])
        rotation = float(body_rotation)
        if not isfinite(rotation):
            raise ValueError("body_rotation must be finite")
        c, s = cos(rotation), sin(rotation)
        return self.from_direction((c * dx + s * dy, -s * dx + c * dy))

class MaterialCoordinateStateField:
    """Periodic sampled state field; state belongs to material samples, not contacts."""
    def __init__(self, *, radius: float, sample_count: int = 32,
                 response_rate: float = 0.5) -> None:
        if not isinstance(sample_count, int) or isinstance(sample_count, bool) or sample_count < 3:
            raise ValueError("sample_count must be an integer >= 3")
        rate = float(response_rate)
        if not isfinite(rate) or not 0.0 < rate <= 1.0:
            raise ValueError("response_rate must be finite and in (0, 1]")
        self.coordinate = CircularMaterialCoordinate(radius)
        self.sample_count = sample_count
        self.response_rate = rate
        self._state = [0.0] * sample_count
        self._tick = 0

    @property
    def tick(self) -> int:
        return self._tick

    @property
    def sample_spacing(self) -> float:
        return self.coordinate.circumference / self.sample_count

    def update(self, inputs: Iterable[tuple[float, float]]) -> MaterialCoordinateFrame:
        loads = [0.0] * self.sample_count
        circumference = self.coordinate.circumference
        for coordinate, strain in inputs:
            position, value = float(coordinate), float(strain)
            if not isfinite(position):
                raise ValueError("material coordinate must be finite")
            if not isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValueError("strain must be finite and in [0, 1]")
            sample_position = (position % circumference) / self.sample_spacing
            left = int(sample_position) % self.sample_count
            fraction = sample_position - int(sample_position)
            right = (left + 1) % self.sample_count
            loads[left] = max(loads[left], value * (1.0 - fraction))
            loads[right] = max(loads[right], value * fraction)
        self._state = [current + self.response_rate * (external - current)
                       for current, external in zip(self._state, loads)]
        frame = MaterialCoordinateFrame(self._tick, tuple(loads), tuple(self._state))
        self._tick += 1
        return frame

    def reset(self) -> None:
        self._state = [0.0] * self.sample_count
        self._tick = 0
