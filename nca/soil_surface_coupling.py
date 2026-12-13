"""Couple water-limited soil evaporation to local surface energy.

Potential evaporation remains an externally supplied atmospheric demand.
Only the water actually removed from the soil bucket is converted to latent
heat and fed back into the surface energy balance.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from nca.astronomy import PlanetOrbit, Star, SurfaceLocation
from nca.local_environment import LocalEnvironmentStep, advance_local_surface
from nca.soil_hydrology import (
    SoilHydrologyProperties,
    SoilWaterForcing,
    SoilWaterState,
    SoilWaterStep,
    advance_soil_water,
)
from nca.shortwave_atmosphere import ShortwaveAtmosphere
from nca.surface_energy import SurfaceThermalProperties, SurfaceThermalState

# Approximate latent heat of vaporization of liquid water near 20 °C.
# It varies with temperature; this fixed reference value is an explicit
# approximation, not a universal constant for all environmental conditions.
LATENT_HEAT_VAPORIZATION_WATER_J_KG = 2.45e6


@dataclass(frozen=True)
class SoilSurfaceStep:
    soil_water: SoilWaterStep
    soil_state_after: SoilWaterState
    environment: LocalEnvironmentStep
    thermal_state_after: SurfaceThermalState
    actual_evaporation_rate_kg_m2_s: float
    latent_heat_flux_w_m2: float


def advance_soil_surface(
    *,
    star: Star,
    planet: PlanetOrbit,
    location: SurfaceLocation,
    atmosphere: ShortwaveAtmosphere,
    soil_state: SoilWaterState,
    soil_properties: SoilHydrologyProperties,
    soil_forcing: SoilWaterForcing,
    thermal_state: SurfaceThermalState,
    thermal_properties: SurfaceThermalProperties,
    elapsed_seconds_from_epoch: float,
    step_seconds: float,
    air_temperature_k: float,
    downwelling_longwave_w_m2: float,
    ground_heat_flux_w_m2: float = 0.0,
    latent_heat_vaporization_j_kg: float = LATENT_HEAT_VAPORIZATION_WATER_J_KG,
) -> SoilSurfaceStep:
    """Advance soil water and surface temperature over the same time interval.

    The soil model limits actual evaporation by available water. Its actual
    evaporated mass is converted to a mean latent heat flux over this step:
    LE = (m_evap / dt) * L_v. Positive LE cools the surface.

    Potential evaporation is still an external forcing; this function does
    not claim to calculate atmospheric evaporative demand.
    """
    if not isfinite(step_seconds) or step_seconds <= 0:
        raise ValueError("step_seconds must be finite and positive")
    if (
        not isfinite(latent_heat_vaporization_j_kg)
        or latent_heat_vaporization_j_kg <= 0
    ):
        raise ValueError("latent heat of vaporization must be finite and positive")

    soil_step = advance_soil_water(
        soil_state, soil_properties, soil_forcing, step_seconds
    )
    actual_evaporation_rate = soil_step.evaporation_kg_m2 / step_seconds
    latent_heat_flux = (
        actual_evaporation_rate * latent_heat_vaporization_j_kg
    )
    environment = advance_local_surface(
        star=star,
        planet=planet,
        location=location,
        atmosphere=atmosphere,
        thermal_state=thermal_state,
        thermal_properties=thermal_properties,
        elapsed_seconds_from_epoch=elapsed_seconds_from_epoch,
        step_seconds=step_seconds,
        air_temperature_k=air_temperature_k,
        downwelling_longwave_w_m2=downwelling_longwave_w_m2,
        latent_heat_flux_w_m2=latent_heat_flux,
        ground_heat_flux_w_m2=ground_heat_flux_w_m2,
    )
    return SoilSurfaceStep(
        soil_water=soil_step,
        soil_state_after=SoilWaterState(soil_step.storage_after_kg_m2),
        environment=environment,
        thermal_state_after=SurfaceThermalState(
            environment.surface_energy.temperature_after_k
        ),
        actual_evaporation_rate_kg_m2_s=actual_evaporation_rate,
        latent_heat_flux_w_m2=latent_heat_flux,
    )
