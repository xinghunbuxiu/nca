"""Separate local thermosensitivity from peripheral synaptic drive in POA units.

The model intentionally exposes two input components without inventing a
combined firing-rate equation. This reflects evidence that intrinsic thermal
sensitivity and synaptic input both shape preoptic warm-sensitive neurons.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from nca.thermal_afferent_relay import ThermalRelayFrame
from nca.thermal_afferents import ThermalPolarity, ThermalSite


@dataclass(frozen=True)
class PreopticUnitParameters:
    local_temperature_reference_k: float
    local_temperature_gain_per_k: float

    def __post_init__(self) -> None:
        if not isfinite(self.local_temperature_reference_k) or self.local_temperature_reference_k <= 0:
            raise ValueError("reference temperature must be finite and above absolute zero")
        if not isfinite(self.local_temperature_gain_per_k) or self.local_temperature_gain_per_k < 0:
            raise ValueError("local temperature gain must be finite and non-negative")


@dataclass(frozen=True)
class PreopticUnitInput:
    unit_id: str
    local_temperature_k: float
    intrinsic_local_component: float
    peripheral_synaptic_components: tuple[tuple[str, float], ...]


@dataclass(frozen=True)
class PreopticThermalFrame:
    tick: int
    relay_source_tick: int
    units: tuple[PreopticUnitInput, ...]


class PreopticThermalInputIntegrator:
    """Decompose local thermal response and incoming peripheral drive.

    The intrinsic component is a configurable, dimensionless experimental
    proxy. Peripheral components preserve each relay signal and are not summed.
    No membrane potential, firing rate, excitation/inhibition balance, or
    effector command is inferred.
    """

    def __init__(self, units: dict[str, PreopticUnitParameters]) -> None:
        if not isinstance(units, dict) or not units:
            raise ValueError("units must be a non-empty mapping")
        for unit_id, parameters in units.items():
            if not isinstance(unit_id, str) or not unit_id.strip():
                raise ValueError("unit IDs must be non-empty strings")
            if not isinstance(parameters, PreopticUnitParameters):
                raise TypeError("each unit requires PreopticUnitParameters")
        self._units = dict(units)
        self._tick = 0
        self._last_relay_tick: int | None = None

    @property
    def tick(self) -> int:
        return self._tick

    def integrate(
        self,
        local_preoptic_temperature_k: float,
        relay_frame: ThermalRelayFrame,
    ) -> PreopticThermalFrame:
        temperature = float(local_preoptic_temperature_k)
        if not isfinite(temperature) or temperature <= 0:
            raise ValueError("local preoptic temperature must be finite and above absolute zero")
        if not isinstance(relay_frame, ThermalRelayFrame):
            raise TypeError("relay_frame must be ThermalRelayFrame")
        if self._last_relay_tick is not None and relay_frame.tick <= self._last_relay_tick:
            raise ValueError("relay ticks must increase strictly")

        peripheral = []
        for signal in relay_frame.signals:
            if not isinstance(signal.source_site, ThermalSite) or not isinstance(signal.polarity, ThermalPolarity):
                raise ValueError("invalid relay signal identity")
            activity = float(signal.source_activity)
            if not isfinite(activity) or not 0.0 <= activity <= 1.0:
                raise ValueError("relay activity must be finite and in [0, 1]")
            if not signal.target_population:
                raise ValueError("relay target population must be non-empty")
            peripheral.append((signal.target_population, activity))

        results = []
        for unit_id, parameters in self._units.items():
            excursion = temperature - parameters.local_temperature_reference_k
            intrinsic = max(0.0, excursion) * parameters.local_temperature_gain_per_k
            intrinsic = min(1.0, intrinsic)
            results.append(PreopticUnitInput(
                unit_id=unit_id,
                local_temperature_k=temperature,
                intrinsic_local_component=intrinsic,
                peripheral_synaptic_components=tuple(peripheral),
            ))

        frame = PreopticThermalFrame(
            tick=self._tick,
            relay_source_tick=relay_frame.tick,
            units=tuple(results),
        )
        self._last_relay_tick = relay_frame.tick
        self._tick += 1
        return frame

    def reset(self) -> None:
        self._tick = 0
        self._last_relay_tick = None
