"""Single-layer soil-water bucket with explicit mass-conserving fluxes.

This is a local soil-column approximation. Precipitation and potential
evaporation are supplied by external weather/energy processes.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class SoilHydrologyProperties:
    water_capacity_kg_m2: float
    infiltration_capacity_kg_m2_s: float
    saturated_drainage_rate_kg_m2_s: float
    drainage_exponent: float

    def __post_init__(self) -> None:
        values = (
            self.water_capacity_kg_m2,
            self.infiltration_capacity_kg_m2_s,
            self.saturated_drainage_rate_kg_m2_s,
            self.drainage_exponent,
        )
        if not all(isfinite(value) for value in values):
            raise ValueError("soil hydrology properties must be finite")
        if self.water_capacity_kg_m2 <= 0:
            raise ValueError("soil water capacity must be positive")
        if self.infiltration_capacity_kg_m2_s < 0:
            raise ValueError("infiltration capacity cannot be negative")
        if self.saturated_drainage_rate_kg_m2_s < 0:
            raise ValueError("drainage rate cannot be negative")
        if self.drainage_exponent <= 0:
            raise ValueError("drainage exponent must be positive")


@dataclass(frozen=True)
class SoilWaterState:
    water_storage_kg_m2: float

    def __post_init__(self) -> None:
        if not isfinite(self.water_storage_kg_m2):
            raise ValueError("soil water storage must be finite")
        if self.water_storage_kg_m2 < 0:
            raise ValueError("soil water storage cannot be negative")


@dataclass(frozen=True)
class SoilWaterForcing:
    precipitation_rate_kg_m2_s: float
    potential_evaporation_rate_kg_m2_s: float

    def __post_init__(self) -> None:
        values = (
            self.precipitation_rate_kg_m2_s,
            self.potential_evaporation_rate_kg_m2_s,
        )
        if not all(isfinite(value) for value in values):
            raise ValueError("water forcing rates must be finite")
        if min(values) < 0:
            raise ValueError("precipitation and evaporation demand cannot be negative")


@dataclass(frozen=True)
class SoilWaterStep:
    storage_before_kg_m2: float
    storage_after_kg_m2: float
    precipitation_kg_m2: float
    infiltration_kg_m2: float
    runoff_kg_m2: float
    evaporation_kg_m2: float
    drainage_kg_m2: float
    mass_balance_residual_kg_m2: float


def advance_soil_water(
    state: SoilWaterState,
    properties: SoilHydrologyProperties,
    forcing: SoilWaterForcing,
    elapsed_seconds: float,
) -> SoilWaterStep:
    """Advance a soil bucket and report every water flux over the time step.

    Infiltration is limited by both a supplied capacity rate and remaining
    storage. Evaporation demand is limited by available stored water.
    Drainage follows a simple saturation-power relation and is also limited
    by available water. Water exceeding infiltration capacity becomes runoff.
    """
    if not isfinite(elapsed_seconds) or elapsed_seconds <= 0:
        raise ValueError("elapsed_seconds must be finite and positive")
    if state.water_storage_kg_m2 > properties.water_capacity_kg_m2:
        raise ValueError("initial soil water exceeds configured capacity")

    precipitation = forcing.precipitation_rate_kg_m2_s * elapsed_seconds
    infiltration_limit = (
        properties.infiltration_capacity_kg_m2_s * elapsed_seconds
    )
    storage_room = (
        properties.water_capacity_kg_m2 - state.water_storage_kg_m2
    )
    infiltration = min(precipitation, infiltration_limit, storage_room)
    runoff = precipitation - infiltration
    available_after_infiltration = state.water_storage_kg_m2 + infiltration

    evaporation_demand = (
        forcing.potential_evaporation_rate_kg_m2_s * elapsed_seconds
    )
    evaporation = min(evaporation_demand, available_after_infiltration)
    available_after_evaporation = available_after_infiltration - evaporation

    saturation = (
        available_after_evaporation / properties.water_capacity_kg_m2
    )
    drainage_demand = (
        properties.saturated_drainage_rate_kg_m2_s
        * saturation ** properties.drainage_exponent
        * elapsed_seconds
    )
    drainage = min(drainage_demand, available_after_evaporation)
    storage_after = available_after_evaporation - drainage

    residual = (
        state.water_storage_kg_m2 + precipitation
        - runoff - evaporation - drainage - storage_after
    )
    return SoilWaterStep(
        storage_before_kg_m2=state.water_storage_kg_m2,
        storage_after_kg_m2=storage_after,
        precipitation_kg_m2=precipitation,
        infiltration_kg_m2=infiltration,
        runoff_kg_m2=runoff,
        evaporation_kg_m2=evaporation,
        drainage_kg_m2=drainage,
        mass_balance_residual_kg_m2=residual,
    )
