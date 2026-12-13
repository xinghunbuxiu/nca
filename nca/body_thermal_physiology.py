"""Passive two-compartment body heat balance (core and skin).

Fluxes and areal heat capacities use SI units. This is a passive thermal
plant model only: it does not implement hypothalamic control, vasomotion,
shivering, sweating, respiration, or a calibrated human parameter set.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class BodyThermalProperties:
    core_areal_heat_capacity_j_m2_k: float
    skin_areal_heat_capacity_j_m2_k: float
    core_skin_conductance_w_m2_k: float
    skin_environment_conductance_w_m2_k: float

    def __post_init__(self) -> None:
        values = (
            self.core_areal_heat_capacity_j_m2_k,
            self.skin_areal_heat_capacity_j_m2_k,
            self.core_skin_conductance_w_m2_k,
            self.skin_environment_conductance_w_m2_k,
        )
        if any(not isfinite(value) for value in values):
            raise ValueError("thermal properties must be finite")
        if min(values[:2]) <= 0 or min(values[2:]) < 0:
            raise ValueError("heat capacities must be positive and conductances non-negative")


@dataclass(frozen=True)
class BodyThermalState:
    core_temperature_k: float
    skin_temperature_k: float

    def __post_init__(self) -> None:
        if any(not isfinite(value) or value <= 0 for value in (
            self.core_temperature_k, self.skin_temperature_k
        )):
            raise ValueError("body temperatures must be finite and above absolute zero")


@dataclass(frozen=True)
class BodyThermalStep:
    state_before: BodyThermalState
    state_after: BodyThermalState
    metabolic_heat_w_m2: float
    core_to_skin_heat_w_m2: float
    skin_to_environment_heat_w_m2: float
    core_energy_change_j_m2: float
    skin_energy_change_j_m2: float
    energy_balance_residual_j_m2: float


def advance_body_thermal_state(
    state: BodyThermalState,
    properties: BodyThermalProperties,
    *,
    ambient_temperature_k: float,
    metabolic_heat_w_m2: float,
    elapsed_seconds: float,
) -> BodyThermalStep:
    """Advance one passive core/skin heat-balance interval using explicit Euler.

    Positive core-to-skin and skin-to-environment fluxes move heat outward.
    Negative skin-to-environment flux means the environment heats the skin.
    The caller must choose a timestep stable for the supplied conductances
    and heat capacities.
    """
    scalars = (ambient_temperature_k, metabolic_heat_w_m2, elapsed_seconds)
    if any(not isfinite(value) for value in scalars):
        raise ValueError("forcing values must be finite")
    if ambient_temperature_k <= 0 or elapsed_seconds <= 0:
        raise ValueError("ambient temperature and timestep must be positive")

    core_skin = (
        properties.core_skin_conductance_w_m2_k
        * (state.core_temperature_k - state.skin_temperature_k)
    )
    skin_environment = (
        properties.skin_environment_conductance_w_m2_k
        * (state.skin_temperature_k - ambient_temperature_k)
    )

    core_energy = (metabolic_heat_w_m2 - core_skin) * elapsed_seconds
    skin_energy = (core_skin - skin_environment) * elapsed_seconds
    core_after = (
        state.core_temperature_k
        + core_energy / properties.core_areal_heat_capacity_j_m2_k
    )
    skin_after = (
        state.skin_temperature_k
        + skin_energy / properties.skin_areal_heat_capacity_j_m2_k
    )
    if not isfinite(core_after) or not isfinite(skin_after) or min(core_after, skin_after) <= 0:
        raise ValueError("thermal timestep is unstable or produced a non-physical temperature")

    # Whole-body stored heat changes by metabolism minus outward environmental
    # heat flow. Internal core/skin exchange cancels exactly.
    residual = (
        core_energy + skin_energy
        - (metabolic_heat_w_m2 - skin_environment) * elapsed_seconds
    )
    return BodyThermalStep(
        state_before=state,
        state_after=BodyThermalState(core_after, skin_after),
        metabolic_heat_w_m2=metabolic_heat_w_m2,
        core_to_skin_heat_w_m2=core_skin,
        skin_to_environment_heat_w_m2=skin_environment,
        core_energy_change_j_m2=core_energy,
        skin_energy_change_j_m2=skin_energy,
        energy_balance_residual_j_m2=residual,
    )
