"""First-order viscoelastic filtering of local surface deformation.

This is a dimensionless, single-relaxation-time approximation. It is not a
calibrated constitutive model for human skin or any particular tissue.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from math import isfinite
from typing import Iterable

from nca.embodied_world import PerceivedObject


@dataclass(frozen=True)
class TissueMechanicalParameters:
    """Experimental parameters; all time is measured in abstract simulation ticks."""

    sectors: int = 8
    response_rate: float = 0.5

    def __post_init__(self) -> None:
        if not isinstance(self.sectors, int) or isinstance(self.sectors, bool) or self.sectors < 2:
            raise ValueError("sectors must be an integer >= 2")
        value = float(self.response_rate)
        if not isfinite(value) or not 0.0 < value <= 1.0:
            raise ValueError("response_rate must be finite and in (0, 1]")


@dataclass(frozen=True)
class TissueMechanicalFrame:
    tick: int
    external_sector_strains: tuple[float, ...]
    internal_sector_strains: tuple[float, ...]


class SurfaceTissueMechanics:
    """Maintain a local, time-dependent deformation state for each surface sector.

    The recurrence is x[t+1] = x[t] + alpha * (u[t] - x[t]).
    It gives a delayed response and exponential-like recovery after unloading.
    This is a first-order phenomenological filter, not a full tissue stress-
    strain constitutive law. It does not infer pain, injury, or comfort.
    """

    def __init__(self, parameters: TissueMechanicalParameters | None = None) -> None:
        self.parameters = parameters or TissueMechanicalParameters()
        self._state = [0.0] * self.parameters.sectors
        self._tick = 0

    @property
    def tick(self) -> int:
        return self._tick

    def update(self, sector_strains: Iterable[float]) -> TissueMechanicalFrame:
        values = tuple(float(value) for value in sector_strains)
        if len(values) != self.parameters.sectors:
            raise ValueError("one external strain value is required per sector")
        if any(not isfinite(value) or not 0.0 <= value <= 1.0 for value in values):
            raise ValueError("external strains must be finite and in [0, 1]")

        alpha = self.parameters.response_rate
        self._state = [
            current + alpha * (external - current)
            for current, external in zip(self._state, values)
        ]
        frame = TissueMechanicalFrame(
            tick=self._tick,
            external_sector_strains=values,
            internal_sector_strains=tuple(self._state),
        )
        self._tick += 1
        return frame

    def filter_perceptions(
        self, perceptions: Iterable[PerceivedObject]
    ) -> tuple[tuple[PerceivedObject, ...], TissueMechanicalFrame]:
        """Filter local contact strain without reading hidden world properties."""
        items = tuple(perceptions)
        strains = [0.0] * self.parameters.sectors
        for item in items:
            if not item.contact or item.body_surface_location is None:
                continue
            strain = float(item.mechanical_strain)
            if not isfinite(strain) or not 0.0 <= strain <= 1.0:
                raise ValueError("perceived mechanical strain must be in [0, 1]")
            sector = self._sector(item.body_surface_location)
            strains[sector] = max(strains[sector], strain)

        frame = self.update(strains)
        filtered = tuple(
            replace(
                item,
                mechanical_strain=(
                    frame.internal_sector_strains[self._sector(item.body_surface_location)]
                    if item.contact and item.body_surface_location is not None
                    else 0.0
                ),
            )
            for item in items
        )
        return filtered, frame

    def _sector(self, location: tuple[float, float]) -> int:
        from math import atan2, floor, pi
        if len(location) != 2 or any(not isfinite(float(value)) for value in location):
            raise ValueError("surface location must contain two finite coordinates")
        if location == (0.0, 0.0):
            raise ValueError("surface location must have a direction")
        angle = atan2(location[1], location[0]) % (2.0 * pi)
        return int(floor(angle / (2.0 * pi / self.parameters.sectors))) % self.parameters.sectors

    def reset(self) -> None:
        self._state = [0.0] * self.parameters.sectors
        self._tick = 0
