"""Thermodynamic state and saturation-limited condensation in a local air column.

Saturation pressure uses the Buck (1981) liquid-water approximation, restricted
here to 0–50 °C. Condensation is an internal transfer: vapour becomes liquid
water, and its latent heat warms the dry-air sensible heat store.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import exp, isfinite

from nca.local_air import AirColumnProperties

WATER_VAPOUR_GAS_CONSTANT_J_KG_K = 461.5
REFERENCE_LATENT_HEAT_VAPORIZATION_J_KG = 2.45e6
MIN_LIQUID_WATER_TEMPERATURE_K = 273.15
MAX_LIQUID_WATER_TEMPERATURE_K = 323.15


def saturation_vapour_pressure_pa(temperature_k: float) -> float:
    """Buck liquid-water saturation pressure for 0–50 °C (Pa)."""
    if not isfinite(temperature_k):
        raise ValueError("temperature must be finite")
    if not MIN_LIQUID_WATER_TEMPERATURE_K <= temperature_k <= MAX_LIQUID_WATER_TEMPERATURE_K:
        raise ValueError("liquid-water Buck relation is restricted to 273.15–323.15 K")
    celsius = temperature_k - 273.15
    pressure_kpa = 0.61121 * exp(
        (18.678 - celsius / 234.5) * (celsius / (257.14 + celsius))
    )
    return pressure_kpa * 1000.0


@dataclass(frozen=True)
class AirMoistureState:
    temperature_k: float
    water_vapour_kg_m2: float
    liquid_condensate_kg_m2: float = 0.0

    def __post_init__(self) -> None:
        values = (self.temperature_k, self.water_vapour_kg_m2, self.liquid_condensate_kg_m2)
        if not all(isfinite(value) for value in values):
            raise ValueError("air moisture state must be finite")
        if not MIN_LIQUID_WATER_TEMPERATURE_K <= self.temperature_k <= MAX_LIQUID_WATER_TEMPERATURE_K:
            raise ValueError("air temperature is outside the liquid-water model range")
        if min(self.water_vapour_kg_m2, self.liquid_condensate_kg_m2) < 0:
            raise ValueError("water stores cannot be negative")


@dataclass(frozen=True)
class AirMoistureDiagnostics:
    vapour_pressure_pa: float
    saturation_vapour_pressure_pa: float
    relative_humidity: float


@dataclass(frozen=True)
class CondensationStep:
    state_before: AirMoistureState
    state_after: AirMoistureState
    diagnostics_before: AirMoistureDiagnostics
    diagnostics_after: AirMoistureDiagnostics
    condensed_kg_m2: float
    latent_heat_released_j_m2: float
    water_mass_balance_residual_kg_m2: float
    energy_balance_residual_j_m2: float


def diagnose_air_moisture(
    state: AirMoistureState, properties: AirColumnProperties
) -> AirMoistureDiagnostics:
    """Diagnose vapour pressure and RH from vapour mass per unit ground area."""
    vapour_pressure = (
        state.water_vapour_kg_m2
        * WATER_VAPOUR_GAS_CONSTANT_J_KG_K
        * state.temperature_k
        / properties.depth_m
    )
    saturation_pressure = saturation_vapour_pressure_pa(state.temperature_k)
    return AirMoistureDiagnostics(
        vapour_pressure_pa=vapour_pressure,
        saturation_vapour_pressure_pa=saturation_pressure,
        relative_humidity=vapour_pressure / saturation_pressure,
    )


def _saturated_vapour_mass_kg_m2(
    temperature_k: float, properties: AirColumnProperties
) -> float:
    pressure = saturation_vapour_pressure_pa(temperature_k)
    return pressure * properties.depth_m / (
        WATER_VAPOUR_GAS_CONSTANT_J_KG_K * temperature_k
    )


def equilibrate_condensation(
    state: AirMoistureState,
    properties: AirColumnProperties,
    *,
    latent_heat_vaporization_j_kg: float = REFERENCE_LATENT_HEAT_VAPORIZATION_J_KG,
) -> CondensationStep:
    """Condense supersaturated vapour and return released latent heat to air.

    The final temperature and remaining vapour mass are solved together:
    T1 = T0 + m_condensed * Lv / (m_dry_air * cp), while final vapour
    mass equals the saturation capacity at T1. A bisection solve avoids
    treating latent warming as a post-hoc temperature correction.
    """
    if not isfinite(latent_heat_vaporization_j_kg) or latent_heat_vaporization_j_kg <= 0:
        raise ValueError("latent heat must be finite and positive")

    before = diagnose_air_moisture(state, properties)
    if before.relative_humidity <= 1.0:
        return CondensationStep(
            state, state, before, before, 0.0, 0.0, 0.0, 0.0
        )

    initial_vapour = state.water_vapour_kg_m2
    heat_capacity = properties.areal_heat_capacity_j_m2_k
    max_temperature = state.temperature_k + (
        initial_vapour * latent_heat_vaporization_j_kg / heat_capacity
    )
    def residual(temperature: float) -> float:
        condensed = initial_vapour - _saturated_vapour_mass_kg_m2(temperature, properties)
        return temperature - state.temperature_k - max(0.0, condensed) * latent_heat_vaporization_j_kg / heat_capacity

    low = state.temperature_k
    high = min(max_temperature, MAX_LIQUID_WATER_TEMPERATURE_K)
    if residual(high) < 0.0:
        raise ValueError("condensation equilibrium lies outside the liquid-water model range")
    for _ in range(100):
        midpoint = (low + high) / 2.0
        if residual(midpoint) > 0.0:
            high = midpoint
        else:
            low = midpoint
    final_temperature = (low + high) / 2.0
    final_vapour = _saturated_vapour_mass_kg_m2(final_temperature, properties)
    condensed = initial_vapour - final_vapour
    if condensed < 0.0:
        raise ArithmeticError("condensation solver produced negative condensate")
    final_liquid = state.liquid_condensate_kg_m2 + condensed
    latent_released = condensed * latent_heat_vaporization_j_kg
    after_state = AirMoistureState(
        final_temperature, final_vapour, final_liquid
    )
    after = diagnose_air_moisture(after_state, properties)
    water_residual = (
        state.water_vapour_kg_m2 + state.liquid_condensate_kg_m2
        - after_state.water_vapour_kg_m2 - after_state.liquid_condensate_kg_m2
    )
    sensible_gain = heat_capacity * (final_temperature - state.temperature_k)
    energy_residual = sensible_gain - latent_released
    return CondensationStep(
        state, after_state, before, after, condensed, latent_released,
        water_residual, energy_residual,
    )
