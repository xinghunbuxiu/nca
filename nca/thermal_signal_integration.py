"""Spatial and temporal integration of regional thermal afferent activity.

This layer preserves local channel activity and computes explicit spatial and
between-tick summaries. It does not infer a conscious thermal quality.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from nca.thermal_afferents import ThermalPolarity, ThermalSite


@dataclass(frozen=True)
class RegionalThermalInput:
    location_id: str
    x: float
    y: float
    site: ThermalSite
    polarity: ThermalPolarity
    activation: float


@dataclass(frozen=True)
class RegionalThermalActivity:
    location_id: str
    x: float
    y: float
    site: ThermalSite
    polarity: ThermalPolarity
    activation: float
    previous_activation: float
    change: float


@dataclass(frozen=True)
class ThermalChannelSpatialSummary:
    site: ThermalSite
    polarity: ThermalPolarity
    active_location_count: int
    peak_activation: float
    mean_activation: float
    centroid_x: float
    centroid_y: float


@dataclass(frozen=True)
class ThermalSignalField:
    tick: int
    locations: tuple[RegionalThermalActivity, ...]
    summaries: tuple[ThermalChannelSpatialSummary, ...]


class ThermalSignalIntegrator:
    """Integrate regional thermal inputs while retaining location and history.

    Coordinates are caller-supplied body-map coordinates, not anatomical
    measurements. A missing location/channel is interpreted as no current
    afferent activity for that location/channel.
    """

    def __init__(self, *, activity_epsilon: float = 1e-9) -> None:
        epsilon = float(activity_epsilon)
        if not isfinite(epsilon) or epsilon < 0:
            raise ValueError("activity_epsilon must be finite and non-negative")
        self.activity_epsilon = epsilon
        self._previous: dict[tuple[str, ThermalSite, ThermalPolarity], float] = {}
        self._coordinates: dict[str, tuple[float, float]] = {}
        self._tick = 0

    @property
    def tick(self) -> int:
        return self._tick

    def integrate(self, inputs: tuple[RegionalThermalInput, ...] | list[RegionalThermalInput]) -> ThermalSignalField:
        if not isinstance(inputs, (tuple, list)):
            raise TypeError("inputs must be a tuple or list of RegionalThermalInput")
        current: dict[tuple[str, ThermalSite, ThermalPolarity], RegionalThermalInput] = {}
        coordinates: dict[str, tuple[float, float]] = {}
        for item in inputs:
            if not isinstance(item, RegionalThermalInput):
                raise TypeError("every input must be RegionalThermalInput")
            if not isinstance(item.location_id, str) or not item.location_id.strip():
                raise ValueError("location_id must be a non-empty string")
            if not isinstance(item.site, ThermalSite) or not isinstance(item.polarity, ThermalPolarity):
                raise ValueError("site and polarity must be valid enums")
            x, y, activation = float(item.x), float(item.y), float(item.activation)
            if any(not isfinite(v) for v in (x, y, activation)):
                raise ValueError("coordinates and activation must be finite")
            if not 0.0 <= activation <= 1.0:
                raise ValueError("activation must be in [0, 1]")
            coordinate = (x, y)
            if item.location_id in coordinates and coordinates[item.location_id] != coordinate:
                raise ValueError("one location_id cannot have multiple coordinates in a frame")
            coordinates[item.location_id] = coordinate
            key = (item.location_id, item.site, item.polarity)
            if key in current:
                raise ValueError("duplicate location/site/channel input")
            current[key] = item

        # Coordinates remain stable across frames so omitted activity can be
        # represented as zero and stimulus removal can be observed.
        for location_id, coordinate in coordinates.items():
            prior = self._coordinates.get(location_id)
            if prior is not None and prior != coordinate:
                raise ValueError("body-map coordinates cannot change between frames")
        all_coordinates = dict(self._coordinates)
        all_coordinates.update(coordinates)
        rows: list[RegionalThermalActivity] = []
        next_previous: dict[tuple[str, ThermalSite, ThermalPolarity], float] = {}
        for location_id, (x, y) in sorted(all_coordinates.items()):
            for site in ThermalSite:
                for polarity in ThermalPolarity:
                    key = (location_id, site, polarity)
                    activation = current[key].activation if key in current else 0.0
                    previous = self._previous.get(key, 0.0)
                    rows.append(RegionalThermalActivity(
                        location_id, x, y, site, polarity,
                        activation, previous, activation - previous,
                    ))
                    next_previous[key] = activation

        summaries: list[ThermalChannelSpatialSummary] = []
        for site in ThermalSite:
            for polarity in ThermalPolarity:
                channel = [
                    row for row in rows
                    if row.site is site and row.polarity is polarity
                ]
                active = [row for row in channel if row.activation > self.activity_epsilon]
                total = sum(row.activation for row in channel)
                if total <= self.activity_epsilon:
                    cx = cy = 0.0
                else:
                    cx = sum(row.x * row.activation for row in channel) / total
                    cy = sum(row.y * row.activation for row in channel) / total
                summaries.append(ThermalChannelSpatialSummary(
                    site=site,
                    polarity=polarity,
                    active_location_count=len(active),
                    peak_activation=max((row.activation for row in channel), default=0.0),
                    mean_activation=total / len(channel) if channel else 0.0,
                    centroid_x=cx,
                    centroid_y=cy,
                ))

        field = ThermalSignalField(self._tick, tuple(rows), tuple(summaries))
        self._previous = next_previous
        self._coordinates = all_coordinates
        self._tick += 1
        return field

    def reset(self) -> None:
        self._previous.clear()
        self._coordinates.clear()
        self._tick = 0
