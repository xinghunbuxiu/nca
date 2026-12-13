"""Map local geometric touch deformation to spatially local receptor signals."""
from __future__ import annotations

from dataclasses import dataclass
from math import atan2, floor, pi
from typing import Iterable

from nca.cellular_sensation import (
    CellSignalNetwork,
    IntercellularSignal,
    MechanosensitiveCell,
    MechanicalStimulus,
    ReceptorResponse,
)
from nca.embodied_world import PerceivedObject


@dataclass(frozen=True)
class CellularTouchResult:
    receptor_responses: tuple[ReceptorResponse, ...]
    propagated_signals: tuple[IntercellularSignal, ...]


class CellularTouchSensor:
    """An eight-sector experimental receptor sheet on the body surface.

    Sector count, threshold, gain and transmission are model parameters, not
    anatomical claims. Only the local strain/location delivered in perception
    frames is used; simulator object IDs and global contact counts are ignored.
    """

    def __init__(
        self,
        *,
        sectors: int = 8,
        threshold: float = 0.0,
        gain: float = 1.0,
        transmission: float = 0.5,
    ) -> None:
        if not isinstance(sectors, int) or isinstance(sectors, bool) or sectors < 2:
            raise ValueError("sectors must be an integer >= 2")
        self.sectors = sectors
        self.cells = tuple(
            MechanosensitiveCell(f"surface-cell-{index}", threshold, gain)
            for index in range(sectors)
        )
        self.network = CellSignalNetwork(
            (f"surface-cell-{index}", f"surface-cell-{(index + 1) % sectors}", transmission)
            for index in range(sectors)
        )

    def _sector(self, location: tuple[float, float]) -> int:
        angle = atan2(location[1], location[0]) % (2.0 * pi)
        return int(floor(angle / (2.0 * pi / self.sectors))) % self.sectors

    def read(self, perceptions: Iterable[PerceivedObject]) -> CellularTouchResult:
        responses: list[ReceptorResponse] = []
        propagated: list[IntercellularSignal] = []
        for item in perceptions:
            if not item.contact or item.mechanical_strain <= 0 or item.body_surface_location is None:
                continue
            cell = self.cells[self._sector(item.body_surface_location)]
            response = cell.transduce(
                MechanicalStimulus(item.mechanical_strain, duration_ms=1.0)
            )
            if response.receptor_signal <= 0:
                continue
            responses.append(response)
            propagated.extend(self.network.propagate(response))
        return CellularTouchResult(tuple(responses), tuple(propagated))
