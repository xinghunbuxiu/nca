"""Couple the soil/surface column to a finite local air column."""
from __future__ import annotations

from dataclasses import dataclass

from nca.astronomy import PlanetOrbit, Star, SurfaceLocation
from nca.local_air import (
    AirColumnProperties, AirColumnState, AirColumnStep, advance_air_column,
)
from nca.soil_hydrology import SoilHydrologyProperties, SoilWaterForcing, SoilWaterState
from nca.soil_surface_coupling import (
    LATENT_HEAT_VAPORIZATION_WATER_J_KG, SoilSurfaceStep, advance_soil_surface,
)
from nca.shortwave_atmosphere import ShortwaveAtmosphere
from nca.surface_energy import SurfaceThermalProperties, SurfaceThermalState


@dataclass(frozen=True)
class SoilAirCoupledStep:
    soil_surface: SoilSurfaceStep
    air: AirColumnStep


def advance_soil_surface_air(
    *,
    star: Star,
    planet: PlanetOrbit,
    location: SurfaceLocation,
    atmosphere: ShortwaveAtmosphere,
    soil_state: SoilWaterState,
    soil_properties: SoilHydrologyProperties,
    soil_forcing: SoilWaterForcing,
    surface_state: SurfaceThermalState,
    surface_properties: SurfaceThermalProperties,
    air_state: AirColumnState,
    air_properties: AirColumnProperties,
    elapsed_seconds_from_epoch: float,
    step_seconds: float,
    downwelling_longwave_w_m2: float,
    ground_heat_flux_w_m2: float = 0.0,
    latent_heat_vaporization_j_kg: float = LATENT_HEAT_VAPORIZATION_WATER_J_KG,
) -> SoilAirCoupledStep:
    """Advance soil, surface and air over one shared time interval.

    Air temperature is the air-column state, not an independent forcing.
    The surface sensible flux is applied with equal magnitude and opposite
    sign to the surface and air energy stores. Actual soil evaporation adds
    water vapour and its latent-energy store to the air column.
    """
    surface = advance_soil_surface(
        star=star, planet=planet, location=location, atmosphere=atmosphere,
        soil_state=soil_state, soil_properties=soil_properties,
        soil_forcing=soil_forcing, thermal_state=surface_state,
        thermal_properties=surface_properties,
        elapsed_seconds_from_epoch=elapsed_seconds_from_epoch,
        step_seconds=step_seconds, air_temperature_k=air_state.temperature_k,
        downwelling_longwave_w_m2=downwelling_longwave_w_m2,
        ground_heat_flux_w_m2=ground_heat_flux_w_m2,
        latent_heat_vaporization_j_kg=latent_heat_vaporization_j_kg,
    )
    air = advance_air_column(
        air_state, air_properties,
        sensible_heat_flux_w_m2=surface.environment.surface_energy.sensible_heat_flux_w_m2,
        evaporated_water_kg_m2=surface.soil_water.evaporation_kg_m2,
        latent_heat_vaporization_j_kg=latent_heat_vaporization_j_kg,
        elapsed_seconds=step_seconds,
    )
    return SoilAirCoupledStep(soil_surface=surface, air=air)
