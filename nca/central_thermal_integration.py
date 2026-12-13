"""Experimental central integration of spatially summarized thermal afferents.

This module keeps cutaneous ascending inputs distinct from core-temperature
feedback inputs. It is a signal-processing abstraction, not an anatomical
simulation of the spinal cord, parabrachial nuclei, or preoptic hypothalamus.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from nca.thermal_afferents import ThermalPolarity, ThermalSite
from nca.thermal_signal_integration import ThermalSignalField


@dataclass(frozen=True)
class CentralThermalChannel:
    site: ThermalSite
    polarity: ThermalPolarity
    pathway: str
    incoming_mean: float
    incoming_peak: float
    integrated_activity: float
    activity_change: float


@dataclass(frozen=True)
class CentralThermalFrame:
    tick: int
    source_tick: int
    channels: tuple[CentralThermalChannel, ...]


class CentralThermalIntegrator:
    """Maintain independent, leaky central activity traces for four channels."""

    def __init__(self, *, integration_rate: float = 0.5) -> None:
        rate = float(integration_rate)
        if not isfinite(rate) or not 0.0 <= rate <= 1.0:
            raise ValueError("integration_rate must be finite and in [0, 1]")
        self.integration_rate = rate
        self._activity = {
            (site, polarity): 0.0
            for site in ThermalSite
            for polarity in ThermalPolarity
        }
        self._tick = 0
        self._last_source_tick: int | None = None

    @property
    def tick(self) -> int:
        return self._tick

    def integrate(self, field: ThermalSignalField) -> CentralThermalFrame:
        if not isinstance(field, ThermalSignalField):
            raise TypeError("field must be ThermalSignalField")
        if self._last_source_tick is not None and field.tick <= self._last_source_tick:
            raise ValueError("source ticks must increase strictly")

        summaries = {}
        for summary in field.summaries:
            if not isinstance(summary.site, ThermalSite) or not isinstance(summary.polarity, ThermalPolarity):
                raise ValueError("invalid thermal channel in source field")
            key = (summary.site, summary.polarity)
            if key in summaries:
                raise ValueError("source field contains duplicate channel summaries")
            mean = float(summary.mean_activation)
            peak = float(summary.peak_activation)
            if (not isfinite(mean) or not isfinite(peak)
                    or not 0.0 <= mean <= 1.0 or not 0.0 <= peak <= 1.0):
                raise ValueError("source activity must be finite and in [0, 1]")
            if mean > peak:
                raise ValueError("mean activation cannot exceed peak activation")
            summaries[key] = summary

        if set(summaries) != set(self._activity):
            raise ValueError("source field must contain exactly four site/polarity summaries")

        channels = []
        next_activity = {}
        for site in ThermalSite:
            for polarity in ThermalPolarity:
                key = (site, polarity)
                summary = summaries[key]
                incoming = float(summary.mean_activation)
                previous = self._activity[key]
                integrated = previous + self.integration_rate * (incoming - previous)
                next_activity[key] = integrated
                channels.append(CentralThermalChannel(
                    site=site,
                    polarity=polarity,
                    pathway=("cutaneous_ascending" if site is ThermalSite.SKIN
                             else "core_temperature_feedback"),
                    incoming_mean=incoming,
                    incoming_peak=float(summary.peak_activation),
                    integrated_activity=integrated,
                    activity_change=integrated - previous,
                ))

        frame = CentralThermalFrame(self._tick, field.tick, tuple(channels))
        self._activity = next_activity
        self._last_source_tick = field.tick
        self._tick += 1
        return frame

    def reset(self) -> None:
        for key in self._activity:
            self._activity[key] = 0.0
        self._tick = 0
        self._last_source_tick = None
