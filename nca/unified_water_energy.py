"""Unified soil–surface–air water and energy step (prototype 22).

One shared local-column interval derives neutral-boundary-layer vapour transfer,
evaporates surface film before soil water, updates surface energy, condenses
supersaturated vapour, then settles condensate to the surface. Newly deposited
water becomes available for evaporation in the next interval.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from nca.astronomy import PlanetOrbit, Star, SurfaceLocation
from nca.atmospheric_transfer import (
    NeutralVapourTransfer,
    NeutralVapourTransferProperties,
    estimate_neutral_vapour_transfer,
)
from nca.condensate_fate import (
    CondensateFateStep,
    CondensateSettlingProperties,
    SurfaceLiquidWaterProperties,
    SurfaceLiquidWaterState,
    advance_condensate_fate,
)
from nca.local_air import AirColumnProperties
from nca.soil_hydrology import (
    SoilHydrologyProperties, SoilWaterForcing, SoilWaterState, SoilWaterStep,
    advance_soil_water,
)
from nca.soil_surface_coupling import LATENT_HEAT_VAPORIZATION_WATER_J_KG
from nca.shortwave_atmosphere import ShortwaveAtmosphere
from nca.surface_energy import SurfaceThermalState
from nca.surface_patch import SurfacePatchProperties, SurfacePatchState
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
    surface_liquid_state_after: SurfaceLiquidWaterState
    surface_patch_state_after: SurfacePatchState
    moisture_before: AirMoistureDiagnostics
    moisture_after_sensible_exchange: AirMoistureDiagnostics
    condensation: CondensationStep
    condensate_fate: CondensateFateStep
    vapour_transfer: NeutralVapourTransfer
    evaporation_demand_kg_m2_s: float
    soil_evaporation_kg_m2: float
    surface_film_evaporation_kg_m2: float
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
    surface_patch_state: SurfacePatchState,
    surface_patch_properties: SurfacePatchProperties,
    air_moisture_state: AirMoistureState,
    air_properties: AirColumnProperties,
    wind_speed_m_s: float,
    measurement_height_m: float,
    condensate_settling_properties: CondensateSettlingProperties,
    elapsed_seconds_from_epoch: float,
    step_seconds: float,
    downwelling_longwave_w_m2: float,
    ground_heat_flux_w_m2: float = 0.0,
    latent_heat_vaporization_j_kg: float = LATENT_HEAT_VAPORIZATION_WATER_J_KG,
) -> UnifiedWaterEnergyStep:
    """Advance one shared local-column interval with mass/energy accounting.

    A single aerodynamic transfer demand is shared by surface film and soil.
    Existing surface film evaporates first; remaining demand is offered to the
    soil bucket. The combined actual evaporation determines surface latent
    cooling and enters air vapour. Sensible exchange then updates air
    temperature, supersaturation condenses, and newly formed condensate settles
    at the end of the step. Newly deposited water cannot evaporate until the
    next interval, avoiding unaccounted same-step latent cooling.
    """
    scalars = (
        precipitation_rate_kg_m2_s,
        elapsed_seconds_from_epoch,
        step_seconds,
        downwelling_longwave_w_m2,
        ground_heat_flux_w_m2,
        latent_heat_vaporization_j_kg,
    )
    if not all(isfinite(value) for value in scalars):
        raise ValueError("unified coupling inputs must be finite")
    if precipitation_rate_kg_m2_s < 0:
        raise ValueError("precipitation cannot be negative")
    if step_seconds <= 0 or latent_heat_vaporization_j_kg <= 0:
        raise ValueError("step and latent heat must be positive")
    if downwelling_longwave_w_m2 < 0:
        raise ValueError("downwelling longwave radiation cannot be negative")
    surface_patch_properties.validate_state(surface_patch_state)
    surface_state = surface_patch_state.thermal
    surface_properties = surface_patch_properties.thermal
    surface_liquid_state = surface_patch_state.liquid_water
    surface_liquid_properties = surface_patch_properties.liquid_water
    vapour_transfer_properties = surface_patch_properties.transfer_properties(
        wind_speed_m_s=wind_speed_m_s,
        measurement_height_m=measurement_height_m,
        air_temperature_k=air_moisture_state.temperature_k,
    )
    if abs(condensate_settling_properties.column_depth_m - air_properties.depth_m) > 1e-9:
        raise ValueError("settling column depth must match the air moisture column")

    transfer = estimate_neutral_vapour_transfer(vapour_transfer_properties)
    transfer_coefficient = transfer.pressure_mass_transfer_coefficient_kg_m2_s_pa
    moisture_before = diagnose_air_moisture(air_moisture_state, air_properties)
    surface_saturation_pressure = saturation_vapour_pressure_pa(surface_state.temperature_k)
    vapour_pressure_difference = max(
        0.0, surface_saturation_pressure - moisture_before.vapour_pressure_pa
    )
    evaporation_demand_rate = transfer_coefficient * vapour_pressure_difference
    evaporation_demand_mass = evaporation_demand_rate * step_seconds

    # Surface film is the exposed liquid reservoir. Soil evaporation receives
    # only the residual aerodynamic demand, preventing two independent sources
    # from each consuming the full transfer capacity in the same interval.
    film_evaporation = min(
        surface_liquid_state.storage_kg_m2, evaporation_demand_mass
    )
    film_after_evaporation = (
        surface_liquid_state.storage_kg_m2 - film_evaporation
    )
    soil_demand_rate = max(
        0.0, evaporation_demand_mass - film_evaporation
    ) / step_seconds
    soil_step = advance_soil_water(
        soil_state,
        soil_properties,
        SoilWaterForcing(
            precipitation_rate_kg_m2_s=precipitation_rate_kg_m2_s,
            potential_evaporation_rate_kg_m2_s=soil_demand_rate,
        ),
        step_seconds,
    )
    soil_evaporation = soil_step.evaporation_kg_m2
    total_evaporation = film_evaporation + soil_evaporation
    latent_flux = total_evaporation * latent_heat_vaporization_j_kg / step_seconds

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
        water_vapour_kg_m2=(
            air_moisture_state.water_vapour_kg_m2 + total_evaporation
        ),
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

    # Deposition happens after the evaporation/energy exchange. A zero transfer
    # coefficient here means newly deposited liquid waits until the next step
    # before it can evaporate and cool the surface.
    condensate_fate = advance_condensate_fate(
        air_state=condensation.state_after,
        surface_state=SurfaceLiquidWaterState(film_after_evaporation),
        settling_properties=condensate_settling_properties,
        surface_properties=surface_liquid_properties,
        surface_temperature_k=environment.surface_energy.temperature_after_k,
        vapour_transfer_coefficient_kg_m2_s_pa=0.0,
        step_seconds=step_seconds,
    )

    water_residual = (
        soil_state.water_storage_kg_m2
        + air_moisture_state.water_vapour_kg_m2
        + air_moisture_state.liquid_condensate_kg_m2
        + surface_liquid_state.storage_kg_m2
        + soil_step.precipitation_kg_m2
        - soil_step.runoff_kg_m2
        - soil_step.drainage_kg_m2
        - condensate_fate.runoff_kg_m2
        - soil_step.storage_after_kg_m2
        - condensate_fate.air_state_after.water_vapour_kg_m2
        - condensate_fate.air_state_after.liquid_condensate_kg_m2
        - condensate_fate.surface_state_after.storage_kg_m2
    )
    evaporation_energy = total_evaporation * latent_heat_vaporization_j_kg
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
        surface_liquid_state_after=condensate_fate.surface_state_after,
        surface_patch_state_after=SurfacePatchState(
            thermal=SurfaceThermalState(environment.surface_energy.temperature_after_k),
            liquid_water=condensate_fate.surface_state_after,
        ),
        moisture_before=moisture_before,
        moisture_after_sensible_exchange=moisture_after_sensible,
        condensation=condensation,
        condensate_fate=condensate_fate,
        vapour_transfer=transfer,
        evaporation_demand_kg_m2_s=evaporation_demand_rate,
        soil_evaporation_kg_m2=soil_evaporation,
        surface_film_evaporation_kg_m2=film_evaporation,
        actual_evaporation_kg_m2=total_evaporation,
        latent_heat_flux_w_m2=latent_flux,
        sensible_energy_to_air_j_m2=sensible_energy,
        water_balance_residual_kg_m2=water_residual,
        energy_exchange_residual_j_m2=energy_residual,
    )
