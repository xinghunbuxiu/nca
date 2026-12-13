"""Configurable peripheral and central thermal afferent channels.

This is an experimental signal encoder, not a calibrated model of human TRP
channels, thermoreceptor firing rates, or hypothalamic neural activity.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from math import isfinite

from nca.body_thermal_physiology import BodyThermalState


class ThermalSite(str, Enum):
    SKIN = "skin"
    CORE = "core"


class ThermalPolarity(str, Enum):
    COOL_SENSITIVE = "cool_sensitive"
    WARM_SENSITIVE = "warm_sensitive"


@dataclass(frozen=True)
class ThermalReceptorParameters:
    threshold_temperature_k: float
    gain_per_k: float

    def __post_init__(self) -> None:
        if not isfinite(self.threshold_temperature_k) or self.threshold_temperature_k <= 0:
            raise ValueError("threshold_temperature_k must be finite and above absolute zero")
        if not isfinite(self.gain_per_k) or self.gain_per_k < 0:
            raise ValueError("gain_per_k must be finite and non-negative")


@dataclass(frozen=True)
class ThermalAfferentResponse:
    site: ThermalSite
    polarity: ThermalPolarity
    local_temperature_k: float
    activation: float


@dataclass(frozen=True)
class ThermalSensoryFrame:
    tick: int
    responses: tuple[ThermalAfferentResponse, ...]


class ThermalAfferentReceptor:
    """One directional thermal channel with an explicit experimental threshold."""

    def __init__(
        self,
        site: ThermalSite,
        polarity: ThermalPolarity,
        parameters: ThermalReceptorParameters,
    ) -> None:
        if not isinstance(site, ThermalSite) or not isinstance(polarity, ThermalPolarity):
            raise ValueError("site and polarity must be valid enum values")
        if not isinstance(parameters, ThermalReceptorParameters):
            raise TypeError("parameters must be ThermalReceptorParameters")
        self.site = site
        self.polarity = polarity
        self.parameters = parameters

    def read(self, temperature_k: float) -> ThermalAfferentResponse:
        value = float(temperature_k)
        if not isfinite(value) or value <= 0:
            raise ValueError("temperature_k must be finite and above absolute zero")
        if self.polarity is ThermalPolarity.WARM_SENSITIVE:
            excursion = value - self.parameters.threshold_temperature_k
        else:
            excursion = self.parameters.threshold_temperature_k - value
        activation = min(1.0, max(0.0, excursion) * self.parameters.gain_per_k)
        return ThermalAfferentResponse(
            site=self.site,
            polarity=self.polarity,
            local_temperature_k=value,
            activation=activation,
        )


class ThermalAfferentSensor:
    """Reads local skin and core temperatures into separate afferent channels.

    The sensor has no access to ambient temperature, hidden world state, or
    thermoregulatory effectors. It only receives the body's local thermal state.
    """

    def __init__(
        self,
        parameters: dict[tuple[ThermalSite, ThermalPolarity], ThermalReceptorParameters],
    ) -> None:
        expected = {
            (site, polarity)
            for site in ThermalSite
            for polarity in ThermalPolarity
        }
        if set(parameters) != expected:
            raise ValueError("parameters must define exactly the four site/polarity channels")
        self._receptors = tuple(
            ThermalAfferentReceptor(site, polarity, parameters[(site, polarity)])
            for site in ThermalSite
            for polarity in ThermalPolarity
        )
        self._tick = 0

    @property
    def tick(self) -> int:
        return self._tick

    def read(self, state: BodyThermalState) -> ThermalSensoryFrame:
        if not isinstance(state, BodyThermalState):
            raise TypeError("state must be BodyThermalState")
        temperatures = {
            ThermalSite.SKIN: state.skin_temperature_k,
            ThermalSite.CORE: state.core_temperature_k,
        }
        responses = tuple(
            receptor.read(temperatures[receptor.site])
            for receptor in self._receptors
        )
        frame = ThermalSensoryFrame(self._tick, responses)
        self._tick += 1
        return frame

    def reset(self) -> None:
        self._tick = 0
