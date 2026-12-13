"""Anatomically constrained relay paths for experimental thermal inputs.

The topology represents selected rodent thermoregulatory afferent pathways.
It deliberately does not invent synaptic weights, firing rates, or cross-channel
inhibition. Values are passed through unchanged as dimensionless activities.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from nca.thermal_afferents import ThermalPolarity, ThermalSite
from nca.thermal_signal_integration import ThermalSignalField


@dataclass(frozen=True)
class ThermalRelaySignal:
    source_site: ThermalSite
    polarity: ThermalPolarity
    source_activity: float
    relay_path: tuple[str, ...]
    target_population: str


@dataclass(frozen=True)
class ThermalRelayFrame:
    tick: int
    source_tick: int
    signals: tuple[ThermalRelaySignal, ...]


class ThermalAfferentRelay:
    """Route cutaneous and core signals through distinct documented paths.

    Cutaneous cooling: spinal dorsal horn -> external lateral LPB -> MnPO.
    Cutaneous warming: spinal dorsal horn -> dorsal LPB -> MnPO.
    Core signals are delivered as local/deep-body thermal inputs to POA
    populations; this is a source label, not a claim of one exclusive tract.
    """

    def __init__(self) -> None:
        self._tick = 0
        self._last_source_tick: int | None = None

    @property
    def tick(self) -> int:
        return self._tick

    @staticmethod
    def _validate(field: ThermalSignalField) -> dict[tuple[ThermalSite, ThermalPolarity], float]:
        if not isinstance(field, ThermalSignalField):
            raise TypeError("field must be ThermalSignalField")
        result = {}
        for item in field.summaries:
            if not isinstance(item.site, ThermalSite) or not isinstance(item.polarity, ThermalPolarity):
                raise ValueError("invalid channel identity")
            key = (item.site, item.polarity)
            if key in result:
                raise ValueError("duplicate channel summary")
            mean = float(item.mean_activation)
            peak = float(item.peak_activation)
            if not isfinite(mean) or not isfinite(peak) or not 0 <= mean <= peak <= 1:
                raise ValueError("channel activities must satisfy 0 <= mean <= peak <= 1")
            result[key] = mean
        expected = {(site, polarity) for site in ThermalSite for polarity in ThermalPolarity}
        if set(result) != expected:
            raise ValueError("exactly four thermal channels are required")
        return result

    def relay(self, field: ThermalSignalField) -> ThermalRelayFrame:
        values = self._validate(field)
        if self._last_source_tick is not None and field.tick <= self._last_source_tick:
            raise ValueError("source ticks must increase strictly")

        signals = []
        for polarity in ThermalPolarity:
            activity = values[(ThermalSite.SKIN, polarity)]
            if activity > 0:
                if polarity is ThermalPolarity.COOL_SENSITIVE:
                    path = ("skin_thermoreceptor_afferent", "spinal_dorsal_horn",
                            "lateral_parabrachial_external_lateral", "preoptic_median_nucleus")
                    target = "preoptic_cooling_responsive_population"
                else:
                    path = ("skin_thermoreceptor_afferent", "spinal_dorsal_horn",
                            "lateral_parabrachial_dorsal", "preoptic_median_nucleus")
                    target = "preoptic_warming_responsive_population"
                signals.append(ThermalRelaySignal(
                    ThermalSite.SKIN, polarity, activity, path, target
                ))

        for polarity in ThermalPolarity:
            activity = values[(ThermalSite.CORE, polarity)]
            if activity > 0:
                target = ("preoptic_local_cooling_responsive_population"
                          if polarity is ThermalPolarity.COOL_SENSITIVE
                          else "preoptic_local_warming_responsive_population")
                signals.append(ThermalRelaySignal(
                    ThermalSite.CORE, polarity, activity,
                    ("deep_body_or_brain_thermal_input", "preoptic_area_local_input"),
                    target,
                ))

        frame = ThermalRelayFrame(self._tick, field.tick, tuple(signals))
        self._last_source_tick = field.tick
        self._tick += 1
        return frame

    def reset(self) -> None:
        self._tick = 0
        self._last_source_tick = None
