"""Area-weighted surface evaporation and sensible exchange with one air column.

Each surface patch calculates its own vapour-pressure gradient, aerodynamic
transfer, available water and surface energy response. Actual water and heat
fluxes are then area-weighted and applied to the shared local air column once.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from nca.atmospheric_transfer import (
    NeutralVapourTransfer, estimate_neutral_vapour_transfer,
)
from nca.local_air import AirColumnProperties
from nca.soil_hydrology import (
    SoilHydrologyProperties, SoilWaterForcing, SoilWaterState, SoilWaterStep,
    advance_soil_water,
)
from nca.condensate_fate import SurfaceLiquidWaterState
from nca.surface_energy import (
    SurfaceEnergyForcing, SurfaceEnergyStep, SurfaceThermalState,
    advance_surface_temperature,
)
from nca.surface_mosaic import SurfacePatchElement
from nca.surface_patch import SurfacePatchState
from nca.vapour_thermodynamics import (
    AirMoistureDiagnostics, AirMoistureState, CondensationStep,
    diagnose_air_moisture, equilibrate_condensation,
    saturation_vapour_pressure_pa,
)
from nca.soil_surface_coupling import LATENT_HEAT_VAPORIZATION_WATER_J_KG


@dataclass(frozen=True)
class MosaicWaterPatch:
    surface: SurfacePatchElement
    soil_state: SoilWaterState
    soil_properties: SoilHydrologyProperties
    precipitation_rate_kg_m2_s: float
    wind_speed_m_s: float
    measurement_height_m: float

    def __post_init__(self) -> None:
        values = (
            self.precipitation_rate_kg_m2_s,
            self.wind_speed_m_s,
            self.measurement_height_m,
        )
        if not all(isfinite(value) for value in values):
            raise ValueError("patch water/transfer inputs must be finite")
        if self.precipitation_rate_kg_m2_s < 0:
            raise ValueError("patch precipitation cannot be negative")
        if self.wind_speed_m_s <= 0 or self.measurement_height_m <= 0:
            raise ValueError("patch wind speed and measurement height must be positive")
        self.surface.properties.validate_state(self.surface.state)
        if self.soil_state.water_storage_kg_m2 > self.soil_properties.water_capacity_kg_m2:
            raise ValueError("patch soil storage exceeds configured capacity")


@dataclass(frozen=True)
class MosaicPatchEnergyForcing:
    patch_id: str
    direct_shortwave_w_m2: float
    diffuse_shortwave_w_m2: float
    downwelling_longwave_w_m2: float
    ground_heat_flux_w_m2: float = 0.0

    def __post_init__(self) -> None:
        values = (
            self.direct_shortwave_w_m2,
            self.diffuse_shortwave_w_m2,
            self.downwelling_longwave_w_m2,
            self.ground_heat_flux_w_m2,
        )
        if not self.patch_id or not all(isfinite(value) for value in values):
            raise ValueError("patch forcing ID and fluxes must be valid")
        if min(
            self.direct_shortwave_w_m2,
            self.diffuse_shortwave_w_m2,
            self.downwelling_longwave_w_m2,
        ) < 0:
            raise ValueError("incoming radiation cannot be negative")


@dataclass(frozen=True)
class MosaicPatchExchange:
    patch_id: str
    patch_after: MosaicWaterPatch
    soil_step: SoilWaterStep
    surface_energy_step: SurfaceEnergyStep
    vapour_transfer: NeutralVapourTransfer
    evaporation_demand_kg_m2: float
    surface_film_evaporation_kg_m2: float
    soil_evaporation_kg_m2: float
    actual_evaporation_kg_m2: float
    film_infiltration_kg_m2: float


@dataclass(frozen=True)
class SharedAirMosaicStep:
    patches_after: tuple[MosaicWaterPatch, ...]
    patch_exchanges: tuple[MosaicPatchExchange, ...]
    air_state_before: AirMoistureState
    air_state_after_sensible: AirMoistureState
    air_state_after: AirMoistureState
    moisture_before: AirMoistureDiagnostics
    moisture_after_sensible: AirMoistureDiagnostics
    condensation: CondensationStep
    area_weighted_evaporation_kg_m2: float
    area_weighted_sensible_heat_flux_w_m2: float
    area_weighted_latent_heat_flux_w_m2: float
    area_weighted_net_surface_energy_flux_w_m2: float
    water_balance_residual_kg_m2: float
    energy_exchange_residual_j_m2: float


def advance_surface_mosaic_shared_air(
    *,
    patches: tuple[MosaicWaterPatch, ...],
    forcings: tuple[MosaicPatchEnergyForcing, ...],
    air_state: AirMoistureState,
    air_properties: AirColumnProperties,
    step_seconds: float,
    latent_heat_vaporization_j_kg: float = LATENT_HEAT_VAPORIZATION_WATER_J_KG,
) -> SharedAirMosaicStep:
    """Advance each patch and update the common air column exactly once."""
    if not patches:
        raise ValueError("at least one water-bearing surface patch is required")
    if not isfinite(step_seconds) or step_seconds <= 0:
        raise ValueError("step_seconds must be finite and positive")
    if not isfinite(latent_heat_vaporization_j_kg) or latent_heat_vaporization_j_kg <= 0:
        raise ValueError("latent heat must be finite and positive")

    patch_ids = [patch.surface.patch_id for patch in patches]
    forcing_ids = [forcing.patch_id for forcing in forcings]
    if len(set(patch_ids)) != len(patch_ids) or len(set(forcing_ids)) != len(forcing_ids):
        raise ValueError("patch and forcing IDs must be unique")
    if set(patch_ids) != set(forcing_ids):
        raise ValueError("each patch must have exactly one energy forcing")
    area_total = sum(patch.surface.area_fraction for patch in patches)
    if abs(area_total - 1.0) > 1e-9:
        raise ValueError("patch area fractions must sum to one")

    moisture_before = diagnose_air_moisture(air_state, air_properties)
    forcing_by_id = {item.patch_id: item for item in forcings}
    exchanges: list[MosaicPatchExchange] = []
    updated_patches: list[MosaicWaterPatch] = []
    weighted_evaporation = 0.0
    weighted_sensible = 0.0
    weighted_latent = 0.0
    weighted_net = 0.0
    weighted_initial_water = 0.0
    weighted_precipitation = 0.0
    weighted_soil_losses = 0.0
    weighted_final_soil = 0.0
    weighted_final_film = 0.0

    for patch in patches:
        surface = patch.surface
        fraction = surface.area_fraction
        transfer_properties = surface.properties.transfer_properties(
            wind_speed_m_s=patch.wind_speed_m_s,
            measurement_height_m=patch.measurement_height_m,
            air_temperature_k=air_state.temperature_k,
        )
        transfer = estimate_neutral_vapour_transfer(transfer_properties)
        surface_vapour_pressure = saturation_vapour_pressure_pa(
            surface.state.thermal.temperature_k
        )
        demand_rate = (
            transfer.pressure_mass_transfer_coefficient_kg_m2_s_pa
            * max(0.0, surface_vapour_pressure - moisture_before.vapour_pressure_pa)
        )
        demand_mass = demand_rate * step_seconds

        film_evaporation = min(
            surface.state.liquid_water.storage_kg_m2, demand_mass
        )
        film_after = surface.state.liquid_water.storage_kg_m2 - film_evaporation
        soil_demand_rate = max(0.0, demand_mass - film_evaporation) / step_seconds
        soil_step = advance_soil_water(
            patch.soil_state,
            patch.soil_properties,
            SoilWaterForcing(
                precipitation_rate_kg_m2_s=patch.precipitation_rate_kg_m2_s,
                potential_evaporation_rate_kg_m2_s=soil_demand_rate,
            ),
            step_seconds,
        )
        actual_evaporation = film_evaporation + soil_step.evaporation_kg_m2
        # End-of-step operator split: remaining surface film infiltrates into
        # the patch soil, limited by soil hydraulic capacity and storage room.
        infiltration = min(
            film_after,
            patch.soil_properties.infiltration_capacity_kg_m2_s * step_seconds,
            patch.soil_properties.water_capacity_kg_m2 - soil_step.storage_after_kg_m2,
        )
        film_after -= infiltration
        soil_storage_after = soil_step.storage_after_kg_m2 + infiltration
        latent_flux = (
            actual_evaporation * latent_heat_vaporization_j_kg / step_seconds
        )
        energy_forcing = forcing_by_id[surface.patch_id]
        surface_energy = advance_surface_temperature(
            surface.state.thermal,
            surface.properties.thermal,
            SurfaceEnergyForcing(
                direct_shortwave_w_m2=energy_forcing.direct_shortwave_w_m2,
                diffuse_shortwave_w_m2=energy_forcing.diffuse_shortwave_w_m2,
                downwelling_longwave_w_m2=energy_forcing.downwelling_longwave_w_m2,
                air_temperature_k=air_state.temperature_k,
                latent_heat_flux_w_m2=latent_flux,
                ground_heat_flux_w_m2=energy_forcing.ground_heat_flux_w_m2,
            ),
            step_seconds,
        )
        surface_after = SurfacePatchElement(
            patch_id=surface.patch_id,
            area_fraction=fraction,
            properties=surface.properties,
            state=SurfacePatchState(
                thermal=SurfaceThermalState(surface_energy.temperature_after_k),
                liquid_water=SurfaceLiquidWaterState(film_after),
            ),
        )
        patch_after = MosaicWaterPatch(
            surface=surface_after,
            soil_state=SoilWaterState(soil_storage_after),
            soil_properties=patch.soil_properties,
            precipitation_rate_kg_m2_s=patch.precipitation_rate_kg_m2_s,
            wind_speed_m_s=patch.wind_speed_m_s,
            measurement_height_m=patch.measurement_height_m,
        )
        updated_patches.append(patch_after)
        exchanges.append(MosaicPatchExchange(
            patch_id=surface.patch_id,
            patch_after=patch_after,
            soil_step=soil_step,
            surface_energy_step=surface_energy,
            vapour_transfer=transfer,
            evaporation_demand_kg_m2=demand_mass,
            surface_film_evaporation_kg_m2=film_evaporation,
            soil_evaporation_kg_m2=soil_step.evaporation_kg_m2,
            actual_evaporation_kg_m2=actual_evaporation,
            film_infiltration_kg_m2=infiltration,
        ))

        weighted_evaporation += fraction * actual_evaporation
        weighted_sensible += fraction * surface_energy.sensible_heat_flux_w_m2
        weighted_latent += fraction * latent_flux
        weighted_net += fraction * surface_energy.net_energy_flux_w_m2
        weighted_initial_water += fraction * (
            patch.soil_state.water_storage_kg_m2
            + surface.state.liquid_water.storage_kg_m2
        )
        weighted_precipitation += fraction * soil_step.precipitation_kg_m2
        weighted_soil_losses += fraction * (
            soil_step.runoff_kg_m2 + soil_step.drainage_kg_m2
        )
        weighted_final_soil += fraction * soil_storage_after
        weighted_final_film += fraction * film_after

    sensible_energy_to_air = weighted_sensible * step_seconds
    air_temperature_after_sensible = (
        air_state.temperature_k
        + sensible_energy_to_air / air_properties.areal_heat_capacity_j_m2_k
    )
    if not isfinite(air_temperature_after_sensible) or air_temperature_after_sensible <= 0:
        raise ValueError("area-weighted sensible exchange produced non-physical air temperature")
    air_after_sensible = AirMoistureState(
        temperature_k=air_temperature_after_sensible,
        water_vapour_kg_m2=air_state.water_vapour_kg_m2 + weighted_evaporation,
        liquid_condensate_kg_m2=air_state.liquid_condensate_kg_m2,
    )
    moisture_after_sensible = diagnose_air_moisture(
        air_after_sensible, air_properties
    )
    condensation = equilibrate_condensation(
        air_after_sensible,
        air_properties,
        latent_heat_vaporization_j_kg=latent_heat_vaporization_j_kg,
    )
    air_after = condensation.state_after

    water_residual = (
        weighted_initial_water
        + air_state.water_vapour_kg_m2
        + air_state.liquid_condensate_kg_m2
        + weighted_precipitation
        - weighted_soil_losses
        - weighted_final_soil
        - weighted_final_film
        - air_after.water_vapour_kg_m2
        - air_after.liquid_condensate_kg_m2
    )
    evaporation_energy = weighted_evaporation * latent_heat_vaporization_j_kg
    energy_residual = (
        evaporation_energy - weighted_latent * step_seconds
        + sensible_energy_to_air - weighted_sensible * step_seconds
        + condensation.energy_balance_residual_j_m2
    )
    return SharedAirMosaicStep(
        patches_after=tuple(updated_patches),
        patch_exchanges=tuple(exchanges),
        air_state_before=air_state,
        air_state_after_sensible=air_after_sensible,
        air_state_after=air_after,
        moisture_before=moisture_before,
        moisture_after_sensible=moisture_after_sensible,
        condensation=condensation,
        area_weighted_evaporation_kg_m2=weighted_evaporation,
        area_weighted_sensible_heat_flux_w_m2=weighted_sensible,
        area_weighted_latent_heat_flux_w_m2=weighted_latent,
        area_weighted_net_surface_energy_flux_w_m2=weighted_net,
        water_balance_residual_kg_m2=water_residual,
        energy_exchange_residual_j_m2=energy_residual,
    )
