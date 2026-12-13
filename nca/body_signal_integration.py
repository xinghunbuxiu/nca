"""Spatial integration of local tactile channels without semantic labels.

The output is a body-surface activity field, not a named feeling or a
single global scalar. Channel identities and sector topology are preserved.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import cos, sin, pi, isfinite

from nca.cellular_touch_adaptation import AdaptiveCellularTouchResult
from nca.receptor_adaptation import AdaptationMode


@dataclass(frozen=True)
class SectorActivity:
    sector: int
    change_sensitive: float
    sustained: float


@dataclass(frozen=True)
class ChannelSpatialSummary:
    mode: AdaptationMode
    active_sector_count: int
    peak_amplitude: float
    mean_amplitude: float
    direction_x: float
    direction_y: float


@dataclass(frozen=True)
class BodySignalField:
    tick: int
    sectors: tuple[SectorActivity, ...]
    summaries: tuple[ChannelSpatialSummary, ...]
    adjacent_active_pairs: tuple[tuple[int, int, AdaptationMode], ...]


class BodySignalIntegrator:
    """Convert per-receptor responses into a spatially indexed body signal.

    Each channel is integrated independently. Direction is a normalized
    circular weighted vector over sector centers; it is zero when the vector
    cancels or there is no activity. It is a geometric summary, not a body
    location estimate or an emotional interpretation.
    """

    def __init__(self, *, sectors: int = 8, activity_epsilon: float = 1e-9) -> None:
        if not isinstance(sectors, int) or isinstance(sectors, bool) or sectors < 2:
            raise ValueError("sectors must be an integer >= 2")
        epsilon = float(activity_epsilon)
        if not isfinite(epsilon) or epsilon < 0.0:
            raise ValueError("activity_epsilon must be finite and non-negative")
        self.sectors = sectors
        self.activity_epsilon = epsilon

    def integrate(self, result: AdaptiveCellularTouchResult) -> BodySignalField:
        if not isinstance(result, AdaptiveCellularTouchResult):
            raise TypeError("result must be AdaptiveCellularTouchResult")
        if len(result.sector_strains) != self.sectors:
            raise ValueError("sensor result sector count does not match integrator")
        values: dict[tuple[int, AdaptationMode], float] = {}
        for item in result.channel_responses:
            if not 0 <= item.sector < self.sectors:
                raise ValueError("response sector is outside configured surface")
            if item.mode not in AdaptationMode:
                raise ValueError("unknown adaptation channel")
            signal = float(item.response.signal)
            if not isfinite(signal) or not 0.0 <= signal <= 1.0:
                raise ValueError("channel signal must be finite and in [0, 1]")
            key = (item.sector, item.mode)
            if key in values:
                raise ValueError("duplicate sector/channel response")
            values[key] = signal

        expected = self.sectors * len(AdaptationMode)
        if len(values) != expected:
            raise ValueError("result must contain exactly one response per sector/channel")

        rows = []
        for sector in range(self.sectors):
            rows.append(SectorActivity(
                sector=sector,
                change_sensitive=values[(sector, AdaptationMode.CHANGE_SENSITIVE)],
                sustained=values[(sector, AdaptationMode.SUSTAINED)],
            ))

        summaries = []
        adjacent = []
        for mode in AdaptationMode:
            amplitudes = [values[(sector, mode)] for sector in range(self.sectors)]
            active = [i for i, amplitude in enumerate(amplitudes)
                      if amplitude > self.activity_epsilon]
            total = sum(amplitudes)
            x = sum(amplitudes[i] * cos(2.0 * pi * (i + 0.5) / self.sectors)
                    for i in range(self.sectors))
            y = sum(amplitudes[i] * sin(2.0 * pi * (i + 0.5) / self.sectors)
                    for i in range(self.sectors))
            magnitude = (x * x + y * y) ** 0.5
            if magnitude <= self.activity_epsilon:
                direction_x = direction_y = 0.0
            else:
                direction_x, direction_y = x / magnitude, y / magnitude
            summaries.append(ChannelSpatialSummary(
                mode=mode,
                active_sector_count=len(active),
                peak_amplitude=max(amplitudes, default=0.0),
                mean_amplitude=total / self.sectors,
                direction_x=direction_x,
                direction_y=direction_y,
            ))
            for index in range(self.sectors):
                following = (index + 1) % self.sectors
                if (amplitudes[index] > self.activity_epsilon
                        and amplitudes[following] > self.activity_epsilon):
                    adjacent.append((index, following, mode))

        return BodySignalField(
            tick=result.tick,
            sectors=tuple(rows),
            summaries=tuple(summaries),
            adjacent_active_pairs=tuple(adjacent),
        )
