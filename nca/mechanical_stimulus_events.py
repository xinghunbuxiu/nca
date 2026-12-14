"""Derive local mechanical-change events from successive receptor inputs.

This module identifies changes in a measured sector-strain signal. It does not
claim that a mechanical transition is a single biological neural event.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Iterable


@dataclass(frozen=True)
class MechanicalStimulusEvent:
    stimulus_event_id: str
    tick: int
    sector: int
    kind: str
    previous_strain: float
    current_strain: float
    delta: float


class MechanicalStimulusEventDetector:
    """Turn sector-load transitions into traceable experimental event records.

    A stable caller-supplied namespace plus detector tick and sector forms the
    event ID. At most one event is emitted per sector per frame because the
    current upstream interface supplies one merged scalar strain per sector.
    """

    def __init__(
        self, *, source_namespace: str, sectors: int
    ) -> None:
        if not isinstance(source_namespace, str) or not source_namespace.strip():
            raise ValueError("source_namespace must be a non-empty string")
        if not isinstance(sectors, int) or isinstance(sectors, bool) or sectors < 2:
            raise ValueError("sectors must be an integer >= 2")
        self.source_namespace = source_namespace
        self.sectors = sectors
        self._previous = [0.0] * sectors
        self._tick = 0

    @property
    def tick(self) -> int:
        return self._tick

    def observe(self, sector_strains: Iterable[float]) -> tuple[MechanicalStimulusEvent, ...]:
        values = tuple(float(value) for value in sector_strains)
        if len(values) != self.sectors:
            raise ValueError("one strain value is required per sector")
        if any(not isfinite(value) or not 0.0 <= value <= 1.0 for value in values):
            raise ValueError("sector strains must be finite and in [0, 1]")

        events: list[MechanicalStimulusEvent] = []
        for sector, current in enumerate(values):
            previous = self._previous[sector]
            if current == previous:
                continue
            if previous == 0.0 and current > 0.0:
                kind = "onset"
            elif previous > 0.0 and current == 0.0:
                kind = "release"
            else:
                kind = "change"
            events.append(MechanicalStimulusEvent(
                stimulus_event_id=(
                    f"{self.source_namespace}:{self._tick}:{sector}"
                ),
                tick=self._tick,
                sector=sector,
                kind=kind,
                previous_strain=previous,
                current_strain=current,
                delta=current - previous,
            ))

        self._previous = list(values)
        self._tick += 1
        return tuple(events)

    def reset(self) -> None:
        self._previous = [0.0] * self.sectors
        self._tick = 0
