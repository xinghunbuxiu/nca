"""Couple astronomy, atmospheric shortwave transfer and surface heating.

This is a local process step, not a complete climate model. Air temperature,
downwelling longwave radiation, latent heat and ground heat remain explicit
inputs from processes that are not implemented here yet.
"""
from __future__ import annotations

from dataclasses import dataclass

from nca.astronomy import (
    PlanetOrbit,
    SolarIllumination,
    Star,
    SurfaceLocation,
    compute_solar_illumination,
)
from nca.shortwave_atmosphere import (
    ShortwaveAtmosphere,
    SurfaceShortwave,
    transmit_shortwave,
)
from nca.surface_energy import (
    SurfaceEnergyStep,
    SurfaceEnergyForcing,
    SurfaceThermalProperties,
    SurfaceThermalState,
    advance_surface_temperature,
)


@dataclass(frozen=True)
class LocalEnvironmentStep:
    solar: SolarIllumination
    shortwave: SurfaceShortwave
    surface_energy: SurfaceEnergyStep


def advance_local_surface(
    *,
    star: Star,
    planet: PlanetOrbit,
    location: SurfaceLocation,
    atmosphere: ShortwaveAtmosphere,
    thermal_state: SurfaceThermalState,
    thermal_properties: SurfaceThermalProperties,
    elapsed_seconds_from_epoch: float,
    step_seconds: float,
    air_temperature_k: float,
    downwelling_longwave_w_m2: float,
    latent_heat_flux_w_m2: float = 0.0,
    ground_heat_flux_w_m2: float = 0.0,
) -> LocalEnvironmentStep:
    """Advance one local surface layer using physically connected sunlight.

    Time from epoch determines orbital and rotational illumination. The
    atmospheric column converts top-of-atmosphere direct sunlight into direct
    and diffuse surface shortwave. The energy balance then updates the surface
    temperature. Other energy fluxes are required caller inputs.
    """
    solar = compute_solar_illumination(
        star, planet, location, elapsed_seconds_from_epoch
    )
    shortwave = transmit_shortwave(
        solar.direct_normal_irradiance_w_m2,
        solar.solar_altitude_rad,
        atmosphere,
    )
    forcing = SurfaceEnergyForcing(
        direct_shortwave_w_m2=shortwave.direct_horizontal_w_m2,
        diffuse_shortwave_w_m2=shortwave.diffuse_horizontal_w_m2,
        downwelling_longwave_w_m2=downwelling_longwave_w_m2,
        air_temperature_k=air_temperature_k,
        latent_heat_flux_w_m2=latent_heat_flux_w_m2,
        ground_heat_flux_w_m2=ground_heat_flux_w_m2,
    )
    thermal_step = advance_surface_temperature(
        thermal_state, thermal_properties, forcing, step_seconds
    )
    return LocalEnvironmentStep(
        solar=solar,
        shortwave=shortwave,
        surface_energy=thermal_step,
    )
