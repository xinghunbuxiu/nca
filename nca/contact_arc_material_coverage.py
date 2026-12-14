"""Project circular contact arcs onto fixed material-sample cells.

This is geometric coverage bookkeeping, not a pressure or tissue constitutive model.
Each contact remains separately attributable. Union coverage uses max(), while
overlap_count records how many distinct contact arcs intersect each cell.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite, pi
from typing import Iterable

from nca.circle_contact_geometry import CircleSurfaceContactPatch


@dataclass(frozen=True)
class ContactArcInput:
    contact_id: str
    patch: CircleSurfaceContactPatch


@dataclass(frozen=True)
class ContactArcCoverage:
    contact_id: str
    sample_coverage: tuple[float, ...]


@dataclass(frozen=True)
class MaterialCoverageFrame:
    tick: int
    contacts: tuple[ContactArcCoverage, ...]
    union_coverage: tuple[float, ...]
    overlap_count: tuple[int, ...]
    internal_state: tuple[float, ...]


def _segments(start: float, end: float, circumference: float) -> tuple[tuple[float, float], ...]:
    """Convert a wrapped, positive-length circular interval into linear pieces."""
    start %= circumference
    end %= circumference
    if start < end:
        return ((start, end),)
    if start > end:
        return ((start, circumference), (0.0, end))
    return ()


class ContactArcMaterialField:
    """Map arc coverage to fixed circular material cells and retain cell history.

    Cell i is centered at i * circumference / sample_count. Its geometric
    support is the half-spacing interval around that center. Coverage is the
    exact fraction of that cell's arc length intersected by each contact arc.
    """
    def __init__(self, *, radius: float, sample_count: int = 32,
                 response_rate: float = 0.5) -> None:
        radius = float(radius)
        rate = float(response_rate)
        if not isfinite(radius) or radius <= 0.0:
            raise ValueError("radius must be finite and positive")
        if not isinstance(sample_count, int) or isinstance(sample_count, bool) or sample_count < 3:
            raise ValueError("sample_count must be an integer >= 3")
        if not isfinite(rate) or not 0.0 < rate <= 1.0:
            raise ValueError("response_rate must be finite and in (0, 1]")
        self.radius = radius
        self.circumference = 2.0 * pi * radius
        self.sample_count = sample_count
        self.response_rate = rate
        self.sample_spacing = self.circumference / sample_count
        self._state = [0.0] * sample_count
        self._tick = 0

    @property
    def tick(self) -> int:
        return self._tick

    def _coverage(self, patch: CircleSurfaceContactPatch) -> tuple[float, ...]:
        if patch.covers_entire_surface:
            return (1.0,) * self.sample_count
        if patch.start_coordinate is None or patch.end_coordinate is None:
            return (0.0,) * self.sample_count
        arc_length = float(patch.arc_length)
        if not isfinite(arc_length) or arc_length < 0.0:
            raise ValueError("patch arc_length must be finite and non-negative")
        if arc_length == 0.0:
            return (0.0,) * self.sample_count
        intervals = _segments(patch.start_coordinate, patch.end_coordinate, self.circumference)
        values = []
        half = self.sample_spacing / 2.0
        for index in range(self.sample_count):
            center = index * self.sample_spacing
            cell_parts = _segments(center - half, center + half, self.circumference)
            overlap = sum(
                max(0.0, min(a1, b1) - max(a0, b0))
                for a0, a1 in intervals for b0, b1 in cell_parts
            )
            values.append(min(1.0, max(0.0, overlap / self.sample_spacing)))
        return tuple(values)

    def update(self, contacts: Iterable[ContactArcInput]) -> MaterialCoverageFrame:
        seen = set()
        per_contact = []
        union = [0.0] * self.sample_count
        counts = [0] * self.sample_count
        for item in contacts:
            if not isinstance(item.contact_id, str) or not item.contact_id.strip():
                raise ValueError("contact_id must be a non-empty string")
            if item.contact_id in seen:
                raise ValueError("contact_id must be unique within a frame")
            seen.add(item.contact_id)
            coverage = self._coverage(item.patch)
            per_contact.append(ContactArcCoverage(item.contact_id, coverage))
            for index, value in enumerate(coverage):
                union[index] = max(union[index], value)
                if value > 0.0:
                    counts[index] += 1
        self._state = [
            current + self.response_rate * (load - current)
            for current, load in zip(self._state, union)
        ]
        frame = MaterialCoverageFrame(
            self._tick, tuple(per_contact), tuple(union), tuple(counts), tuple(self._state)
        )
        self._tick += 1
        return frame

    def reset(self) -> None:
        self._state = [0.0] * self.sample_count
        self._tick = 0
