"""Stateful two-channel touch sensing over local body-surface sectors.

This adapter consumes only the current perception frame. Every sector advances
on every read, including zero-strain sectors, so stimulus release is observable.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from nca.cellular_sensation import CellSignalNetwork, IntercellularSignal
from nca.embodied_world import PerceivedObject
from nca.receptor_adaptation import (
    AdaptationMode,
    AdaptationParameters,
    AdaptationResponse,
    AdaptiveMechanoreceptor,
)


@dataclass(frozen=True)
class AdaptiveTouchChannelResponse:
    sector: int
    cell_id: str
    mode: AdaptationMode
    response: AdaptationResponse


@dataclass(frozen=True)
class AdaptiveCellularTouchResult:
    tick: int
    sector_strains: tuple[float, ...]
    channel_responses: tuple[AdaptiveTouchChannelResponse, ...]
    propagated_signals: tuple[IntercellularSignal, ...]


class AdaptiveCellularTouchSensor:
    """Experimental receptor sheet with change-sensitive and sustained channels.

    If multiple perceived contacts map to one sector, their strain is merged
    by maximum, not addition. Sector count and receptor parameters are model
    choices, not anatomical or physiological measurements.
    """

    def __init__(
        self,
        *,
        sectors: int = 8,
        change_parameters: AdaptationParameters | None = None,
        sustained_parameters: AdaptationParameters | None = None,
        transmission: float = 0.5,
    ) -> None:
        if not isinstance(sectors, int) or isinstance(sectors, bool) or sectors < 2:
            raise ValueError("sectors must be an integer >= 2")
        self.sectors = sectors
        self._parameters = {
            AdaptationMode.CHANGE_SENSITIVE: change_parameters or AdaptationParameters(
                mode=AdaptationMode.CHANGE_SENSITIVE
            ),
            AdaptationMode.SUSTAINED: sustained_parameters or AdaptationParameters(
                mode=AdaptationMode.SUSTAINED
            ),
        }
        for mode, parameters in self._parameters.items():
            if not isinstance(parameters, AdaptationParameters) or parameters.mode is not mode:
                raise ValueError(f"{mode.value} parameters must use matching mode")
        self._receptors = {
            (sector, mode): AdaptiveMechanoreceptor(parameters)
            for sector in range(sectors)
            for mode, parameters in self._parameters.items()
        }
        connections = []
        for mode in AdaptationMode:
            for sector in range(sectors):
                left = self._cell_id(sector, mode)
                right = self._cell_id((sector + 1) % sectors, mode)
                connections.append((left, right, transmission))
        self._network = CellSignalNetwork(connections)
        self._tick = 0

    @staticmethod
    def _cell_id(sector: int, mode: AdaptationMode) -> str:
        return f"surface-cell-{sector}:{mode.value}"

    def _sector(self, location: tuple[float, float]) -> int:
        from math import atan2, floor, pi
        angle = atan2(location[1], location[0]) % (2.0 * pi)
        return int(floor(angle / (2.0 * pi / self.sectors))) % self.sectors

    def read(self, perceptions: Iterable[PerceivedObject]) -> AdaptiveCellularTouchResult:
        strains = [0.0] * self.sectors
        for item in perceptions:
            if not item.contact or item.mechanical_strain <= 0 or item.body_surface_location is None:
                continue
            sector = self._sector(item.body_surface_location)
            strains[sector] = max(strains[sector], item.mechanical_strain)

        responses = []
        propagated = []
        for sector, strain in enumerate(strains):
            for mode in AdaptationMode:
                cell_id = self._cell_id(sector, mode)
                response = self._receptors[(sector, mode)].step(strain)
                item = AdaptiveTouchChannelResponse(sector, cell_id, mode, response)
                responses.append(item)
                if response.signal > 0.0:
                    from nca.cellular_sensation import ReceptorResponse
                    propagated.extend(self._network.propagate(
                        ReceptorResponse(cell_id, response.signal, response.signal)
                    ))
        result = AdaptiveCellularTouchResult(
            self._tick, tuple(strains), tuple(responses), tuple(propagated)
        )
        self._tick += 1
        return result

    def reset(self) -> None:
        for receptor in self._receptors.values():
            receptor.reset()
        self._tick = 0
