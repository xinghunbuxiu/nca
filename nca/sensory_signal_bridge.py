"""Bridge peripheral transduction outputs into auditable raw sensory records.

Signals remain channel-specific body activity. This module deliberately does
not translate activation into pain, warmth, danger, object identity, or a
calibrated physical measurement.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import cos, pi, sin, isfinite

from nca.cellular_touch_adaptation import AdaptiveCellularTouchResult
from nca.receptor_adaptation import AdaptationMode
from nca.thermal_signal_integration import ThermalSignalField


@dataclass(frozen=True)
class SensorySignalObservation:
    source_tick: int
    modality: str
    channel: str
    location: tuple[float, float]
    activation: float
    change_magnitude: float = 0.0

    def __post_init__(self) -> None:
        if not isinstance(self.source_tick, int) or isinstance(self.source_tick, bool) or self.source_tick < 0:
            raise ValueError("source_tick must be a non-negative integer")
        for name, value in (("modality", self.modality), ("channel", self.channel)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty")
        if not isinstance(self.location, tuple) or len(self.location) != 2:
            raise ValueError("location must be a pair of coordinates")
        if any(not isfinite(float(value)) for value in self.location):
            raise ValueError("location coordinates must be finite")
        if isinstance(self.activation, bool) or not isfinite(float(self.activation)) or not 0.0 <= self.activation <= 1.0:
            raise ValueError("activation must be finite and in [0, 1]")
        if isinstance(self.change_magnitude, bool) or not isfinite(float(self.change_magnitude)) or not 0.0 <= self.change_magnitude <= 1.0:
            raise ValueError("change_magnitude must be finite and in [0, 1]")

    def to_dict(self) -> dict:
        return {
            "source_tick": self.source_tick,
            "modality": self.modality,
            "channel": self.channel,
            "location": list(self.location),
            "activation": self.activation,
            "change_magnitude": self.change_magnitude,
        }


def touch_signals(frame: AdaptiveCellularTouchResult, *, sectors: int) -> tuple[SensorySignalObservation, ...]:
    """Map receptor-sheet outputs to local body coordinates; propagated copies are excluded."""
    if not isinstance(frame, AdaptiveCellularTouchResult):
        raise TypeError("frame must be AdaptiveCellularTouchResult")
    if not isinstance(sectors, int) or isinstance(sectors, bool) or sectors < 2:
        raise ValueError("sectors must be an integer >= 2")
    if len(frame.sector_strains) != sectors:
        raise ValueError("sectors must match the source sensor")
    result = []
    for item in frame.channel_responses:
        angle = 2.0 * pi * (item.sector + 0.5) / sectors
        result.append(SensorySignalObservation(
            source_tick=frame.tick,
            modality="mechanical_receptor",
            channel=item.mode.value,
            location=(cos(angle), sin(angle)),
            activation=item.response.signal,
            change_magnitude=item.response.change_magnitude,
        ))
    return tuple(result)


def thermal_signals(frame: ThermalSignalField) -> tuple[SensorySignalObservation, ...]:
    """Retain local thermal afferent channel activity without exporting temperature as a measurement."""
    if not isinstance(frame, ThermalSignalField):
        raise TypeError("frame must be ThermalSignalField")
    return tuple(
        SensorySignalObservation(
            source_tick=frame.tick,
            modality="thermal_afferent",
            channel=f"{item.site.value}:{item.polarity.value}",
            location=(item.x, item.y),
            activation=item.activation,
        )
        for item in frame.locations
    )
