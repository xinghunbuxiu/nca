"""Fate of suspended liquid condensate at a local surface (prototype 21).

A well-mixed-column Stokes settling approximation transfers small droplets
to a surface reservoir. Surface water can evaporate back into the air or
overflow the explicitly configured surface retention capacity as runoff.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import exp, isfinite, pi

from nca.vapour_thermodynamics import (
    AirMoistureState,
    WATER_VAPOUR_GAS_CONSTANT_J_KG_K,
    saturation_vapour_pressure_pa,
)

GRAVITY_M_S2 = 9.80665


@dataclass(frozen=True)
class CondensateSettlingProperties:
    droplet_radius_m: float
    liquid_water_density_kg_m3: float
    air_dynamic_viscosity_pa_s: float
    air_density_kg_m3: float
    column_depth_m: float

    def __post_init__(self) -> None:
        values = (
            self.droplet_radius_m,
            self.liquid_water_density_kg_m3,
            self.air_dynamic_viscosity_pa_s,
            self.air_density_kg_m3,
            self.column_depth_m,
        )
        if not all(isfinite(value) for value in values):
            raise ValueError("settling properties must be finite")
        if min(values) <= 0:
            raise ValueError("settling properties must be positive")
        if self.liquid_water_density_kg_m3 <= self.air_density_kg_m3:
            raise ValueError("liquid droplets must be denser than air")


@dataclass(frozen=True)
class SurfaceLiquidWaterProperties:
    retention_capacity_kg_m2: float

    def __post_init__(self) -> None:
        if not isfinite(self.retention_capacity_kg_m2) or self.retention_capacity_kg_m2 < 0:
            raise ValueError("surface retention capacity must be finite and non-negative")


@dataclass(frozen=True)
class SurfaceLiquidWaterState:
    storage_kg_m2: float

    def __post_init__(self) -> None:
        if not isfinite(self.storage_kg_m2) or self.storage_kg_m2 < 0:
            raise ValueError("surface liquid storage must be finite and non-negative")


@dataclass(frozen=True)
class CondensateFateStep:
    air_state_after: AirMoistureState
    surface_state_after: SurfaceLiquidWaterState
    settling_velocity_m_s: float
    droplet_reynolds_number: float
    deposited_kg_m2: float
    evaporated_kg_m2: float
    runoff_kg_m2: float
    water_balance_residual_kg_m2: float


def stokes_terminal_settling_velocity_m_s(
    properties: CondensateSettlingProperties,
) -> tuple[float, float]:
    """Return Stokes terminal velocity and droplet Reynolds number.

    Stokes drag is accepted only for Reynolds number <= 0.1. Larger droplets
    need a non-Stokes drag law and are rejected rather than silently extrapolated.
    """
    radius = properties.droplet_radius_m
    velocity = (
        2.0 * (properties.liquid_water_density_kg_m3 - properties.air_density_kg_m3)
        * GRAVITY_M_S2 * radius ** 2
        / (9.0 * properties.air_dynamic_viscosity_pa_s)
    )
    reynolds = (
        2.0 * radius * properties.air_density_kg_m3 * velocity
        / properties.air_dynamic_viscosity_pa_s
    )
    if reynolds > 0.1:
        raise ValueError("droplet Reynolds number exceeds the Stokes-flow validity limit")
    return velocity, reynolds


def advance_condensate_fate(
    *,
    air_state: AirMoistureState,
    surface_state: SurfaceLiquidWaterState,
    settling_properties: CondensateSettlingProperties,
    surface_properties: SurfaceLiquidWaterProperties,
    surface_temperature_k: float,
    vapour_transfer_coefficient_kg_m2_s_pa: float,
    step_seconds: float,
) -> CondensateFateStep:
    """Advance settling, surface retention/overflow, and liquid evaporation.

    The settling fraction assumes suspended droplets are well mixed through
    the finite column: f = 1 - exp(-v_settle*dt/depth). Surface evaporation
    uses the same pressure-based transfer coefficient convention as prototype
    19, with surface saturation pressure and current air vapour pressure.
    """
    scalars = (
        surface_temperature_k,
        vapour_transfer_coefficient_kg_m2_s_pa,
        step_seconds,
    )
    if not all(isfinite(value) for value in scalars):
        raise ValueError("condensate fate inputs must be finite")
    if not 273.15 <= surface_temperature_k <= 323.15:
        raise ValueError("surface temperature is outside the liquid-water model range")
    if vapour_transfer_coefficient_kg_m2_s_pa < 0 or step_seconds <= 0:
        raise ValueError("transfer coefficient cannot be negative and step must be positive")

    velocity, reynolds = stokes_terminal_settling_velocity_m_s(settling_properties)
    settling_fraction = 1.0 - exp(
        -velocity * step_seconds / settling_properties.column_depth_m
    )
    deposited = air_state.liquid_condensate_kg_m2 * settling_fraction
    airborne_after_settling = air_state.liquid_condensate_kg_m2 - deposited

    surface_available = surface_state.storage_kg_m2 + deposited
    overflow = max(
        0.0, surface_available - surface_properties.retention_capacity_kg_m2
    )
    retained_before_evaporation = surface_available - overflow

    air_vapour_pressure = (
        air_state.water_vapour_kg_m2
        * WATER_VAPOUR_GAS_CONSTANT_J_KG_K
        * air_state.temperature_k
        / settling_properties.column_depth_m
    )
    surface_pressure = saturation_vapour_pressure_pa(surface_temperature_k)
    evaporation_demand = (
        vapour_transfer_coefficient_kg_m2_s_pa
        * max(0.0, surface_pressure - air_vapour_pressure)
        * step_seconds
    )
    evaporated = min(retained_before_evaporation, evaporation_demand)
    surface_after = retained_before_evaporation - evaporated

    air_after = AirMoistureState(
        temperature_k=air_state.temperature_k,
        water_vapour_kg_m2=air_state.water_vapour_kg_m2 + evaporated,
        liquid_condensate_kg_m2=airborne_after_settling,
    )
    residual = (
        air_state.water_vapour_kg_m2
        + air_state.liquid_condensate_kg_m2
        + surface_state.storage_kg_m2
        - air_after.water_vapour_kg_m2
        - air_after.liquid_condensate_kg_m2
        - surface_after.storage_kg_m2
        - overflow
    )
    return CondensateFateStep(
        air_state_after=air_after,
        surface_state_after=SurfaceLiquidWaterState(surface_after),
        settling_velocity_m_s=velocity,
        droplet_reynolds_number=reynolds,
        deposited_kg_m2=deposited,
        evaporated_kg_m2=evaporated,
        runoff_kg_m2=overflow,
        water_balance_residual_kg_m2=residual,
    )
