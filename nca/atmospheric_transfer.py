"""Neutral-boundary-layer estimate of near-surface water-vapour transfer.

The model derives a pressure-based mass-transfer coefficient from wind and
roughness using a neutral, horizontally homogeneous logarithmic profile.
It is a bulk aerodynamic approximation, not a resolved turbulence model.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite, log

from nca.vapour_thermodynamics import WATER_VAPOUR_GAS_CONSTANT_J_KG_K

VON_KARMAN_CONSTANT = 0.4


@dataclass(frozen=True)
class NeutralVapourTransferProperties:
    wind_speed_m_s: float
    measurement_height_m: float
    momentum_roughness_length_m: float
    scalar_roughness_length_m: float
    air_temperature_k: float

    def __post_init__(self) -> None:
        values = (
            self.wind_speed_m_s,
            self.measurement_height_m,
            self.momentum_roughness_length_m,
            self.scalar_roughness_length_m,
            self.air_temperature_k,
        )
        if not all(isfinite(value) for value in values):
            raise ValueError("boundary-layer inputs must be finite")
        if self.wind_speed_m_s <= 0:
            raise ValueError("neutral log-profile requires positive wind speed")
        if self.measurement_height_m <= 0:
            raise ValueError("measurement height must be positive")
        if not 0 < self.momentum_roughness_length_m < self.measurement_height_m:
            raise ValueError("momentum roughness must be positive and below measurement height")
        if not 0 < self.scalar_roughness_length_m < self.measurement_height_m:
            raise ValueError("scalar roughness must be positive and below measurement height")
        if self.air_temperature_k <= 0:
            raise ValueError("air temperature must be above absolute zero")


@dataclass(frozen=True)
class NeutralVapourTransfer:
    aerodynamic_resistance_s_m: float
    pressure_mass_transfer_coefficient_kg_m2_s_pa: float


def estimate_neutral_vapour_transfer(
    properties: NeutralVapourTransferProperties,
) -> NeutralVapourTransfer:
    """Estimate vapour transfer under neutral atmospheric stratification.

    ra = ln(z/z0m) * ln(z/z0q) / (kappa**2 * u)
    k_m = 1 / (ra * Rv * T_air)

    Multiplying k_m by a vapour-pressure difference in Pa gives a mass
    flux in kg m-2 s-1, using rho_v = e/(Rv*T_air). The same reference air
    temperature is used on both sides; large surface-air temperature
    differences require a more explicit surface-vapour-density formulation.
    """
    momentum_log = log(
        properties.measurement_height_m / properties.momentum_roughness_length_m
    )
    scalar_log = log(
        properties.measurement_height_m / properties.scalar_roughness_length_m
    )
    resistance = (
        momentum_log * scalar_log
        / (VON_KARMAN_CONSTANT ** 2 * properties.wind_speed_m_s)
    )
    coefficient = 1.0 / (
        resistance
        * WATER_VAPOUR_GAS_CONSTANT_J_KG_K
        * properties.air_temperature_k
    )
    return NeutralVapourTransfer(
        aerodynamic_resistance_s_m=resistance,
        pressure_mass_transfer_coefficient_kg_m2_s_pa=coefficient,
    )
