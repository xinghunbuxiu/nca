"""Unified soil–surface–air water and energy step (prototype 19).

The local column couples soil evaporation, surface latent cooling, air sensible
exchange, vapour storage and saturation-limited condensation. Precipitation,
downwelling longwave and ground heat remain explicit boundary inputs.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from nca.astronomy import PlanetOrbit, Star, SurfaceLocation
from nca.local_air import AirColumnProperties
from nca.soil_hydrology import (
    SoilHydrologyProperties, SoilWaterForcing, SoilWaterState, SoilWaterStep,
    advance_soil_water,
)
from nca.soil_surface_coupling import LATENT_HEAT_VAPORIZATION_WATER_J_KG
from nca.shortwave_atmosphere import ShortwaveAtmosphere
from nca.surface_energy import (
    SurfaceThermalProperties, SurfaceThermalState,
)
from nca.local_environment import LocalEnvironmentStep, advance_local_surface
from nca.vapour_thermodynamics import (
    AirMoistureDiagnostics, AirMoistureState, CondensationStep,
    diagnose_air_moisture, equilibrate_condensation,
    saturation_vapour_pressure_pa,
)


@dataclass(frozen=True)
class UnifiedWaterEnergyStep:
    soil_water: SoilWaterStep
    soil_state_after: SoilWaterState
    environment: LocalEnvironmentStep
    surface_state_after: SurfaceThermalState
    moisture_before: AirMoistureDiagnostics
    moisture_after_sensible_exchange: AirMoistureDiagnostics
    condensation: CondensationStep
    evaporation_demand_kg_m2_s: float
    actual_evaporation_kg_m2: float
    latent_heat_flux_w_m2: float
    sensible_energy_to_air_j_m2: float
    water_balance_residual_kg_m2: float
    energy_exchange_residual_j_m2: float


def advance_unified_water_energy(
    *,
    star: Star,
    planet: PlanetOrbit,
    location: SurfaceLocation,
    atmosphere: ShortwaveAtmosphere,
    soil_state: SoilWaterState,
    soil_properties: SoilHydrologyProperties,
    precipitation_rate_kg_m2_s: float,
    surface_state: SurfaceThermalState,
    surface_properties: SurfaceThermalProperties,
    air_moisture_state: AirMoistureState,
    air_properties: AirColumnProperties,
    vapour_transfer_coefficient_kg_m2_s_pa: float,
    elapsed_seconds_from_epoch: float,
    step_seconds: float,
    downwelling_longwave_w_m2: float,
    ground_heat_flux_w_m2: float = 0.0,
    latent_heat_vaporization_j_kg: float = LATENT_HEAT_VAPORIZATION_WATER_J_KG,
) -> UnifiedWaterEnergyStep:
    """Advance one shared local-column interval with explicit water/energy transfers.

    Evaporation demand is conductance times the positive surface-to-air vapour
    pressure difference. Actual evaporation is then limited by soil storage,
    infiltration and drainage by the soil bucket. Evaporated mass cools the
    surface and enters the air vapour store. Surface sensible heat is applied
    with equal/opposite energy to dry-air sensible heat. Supersaturated vapour
    then condenses, transferring its latent energy to air sensible heat.
    """
    scalars = (
        precipitation_rate_kg_m2_s,
        vapour_transfer_coefficient_kg_m2_s_pa,
        elapsed_seconds_from_epoch,
        step_seconds,
        downwelling_longwave_w_m2,
        ground_heat_flux_w_m2,
        latent_heat_vaporization_j_kg,
    )
    if not all(isfinite(value) for value in scalars):
        raise ValueError("unified coupling inputs must be finite")
    if precipitation_rate_kg_m2_s < 0 or vapour_transfer_coefficient_kg_m2_s_pa < 0:
        raise ValueError("precipitation and vapour transfer coefficient cannot be negative")
    if step_seconds <= 0 or latent_heat_vaporization_j_kg <= 0:
        raise ValueError("step and latent heat must be positive")
    if downwelling_longwave_w_m2 < 0:
        raise ValueError("downwelling longwave radiation cannot be negative")

    moisture_before = diagnose_air_moisture(air_moisture_state, air_properties)
    surface_saturation_pressure = saturation_vapour_pressure_pa(surface_state.temperature_k)
    vapour_pressure_difference = max(
        0.0, surface_saturation_pressure - moisture_before.vapour_pressure_pa
    )
    evaporation_demand_rate = (
        vapour_transfer_coefficient_kg_m2_s_pa * vapour_pressure_difference
    )

    soil_step = advance_soil_water(
        soil_state,
        soil_properties,
        SoilWaterForcing(
            precipitation_rate_kg_m2_s=precipitation_rate_kg_m2_s,
            potential_evaporation_rate_kg_m2_s=evaporation_demand_rate,
        ),
        step_seconds,
    )
    evaporated = soil_step.evaporation_kg_m2
    latent_flux = evaporated * latent_heat_vaporization_j_kg / step_seconds

    environment = advance_local_surface(
        star=star,
        planet=planet,
        location=location,
        atmosphere=atmosphere,
        thermal_state=surface_state,
        thermal_properties=surface_properties,
        elapsed_seconds_from_epoch=elapsed_seconds_from_epoch,
        step_seconds=step_seconds,
        air_temperature_k=air_moisture_state.temperature_k,
        downwelling_longwave_w_m2=downwelling_longwave_w_m2,
        latent_heat_flux_w_m2=latent_flux,
        ground_heat_flux_w_m2=ground_heat_flux_w_m2,
    )

    sensible_flux = environment.surface_energy.sensible_heat_flux_w_m2
    sensible_energy = sensible_flux * step_seconds
    air_temperature_after_sensible = (
        air_moisture_state.temperature_k
        + sensible_energy / air_properties.areal_heat_capacity_j_m2_k
    )
    if not isfinite(air_temperature_after_sensible) or air_temperature_after_sensible <= 0:
        raise ValueError("sensible exchange produced a non-physical air temperature")

    moisture_after_evaporation_and_sensible = AirMoistureState(
        temperature_k=air_temperature_after_sensible,
        water_vapour_kg_m2=air_moisture_state.water_vapour_kg_m2 + evaporated,
        liquid_condensate_kg_m2=air_moisture_state.liquid_condensate_kg_m2,
    )
    moisture_after_sensible = diagnose_air_moisture(
        moisture_after_evaporation_and_sensible, air_properties
    )
    condensation = equilibrate_condensation(
        moisture_after_evaporation_and_sensible,
        air_properties,
        latent_heat_vaporization_j_kg=latent_heat_vaporization_j_kg,
    )

    water_residual = (
        soil_state.water_storage_kg_m2
        + air_moisture_state.water_vapour_kg_m2
        + air_moisture_state.liquid_condensate_kg_m2
        + soil_step.precipitation_kg_m2
        - soil_step.runoff_kg_m2
        - soil_step.drainage_kg_m2
        - condensation.state_after.water_vapour_kg_m2
        - condensation.state_after.liquid_condensate_kg_m2
        - soil_step.storage_after_kg_m2
    )
    evaporation_energy = evaporated * latent_heat_vaporization_j_kg
    energy_residual = (
        evaporation_energy
        - latent_flux * step_seconds
        + sensible_energy
        - sensible_flux * step_seconds
        + condensation.energy_balance_residual_j_m2
    )
    return UnifiedWaterEnergyStep(
        soil_water=soil_step,
        soil_state_after=SoilWaterState(soil_step.storage_after_kg_m2),
        environment=environment,
        surface_state_after=SurfaceThermalState(
            environment.surface_energy.temperature_after_k
        ),
        moisture_before=moisture_before,
        moisture_after_sensible_exchange=moisture_after_sensible,
        condensation=condensation,
        evaporation_demand_kg_m2_s=evaporation_demand_rate,
        actual_evaporation_kg_m2=evaporated,
        latent_heat_flux_w_m2=latent_flux,
        sensible_energy_to_air_j_m2=sensible_energy,
        water_balance_residual_kg_m2=water_residual,
        energy_exchange_residual_j_m2=energy_residual,
    )
