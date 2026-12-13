"""Coupled heterogeneous surface patches, layered soils and one shared air column.

The surface/soil interface conductance is an explicit measured/configured
parameter. Positive interface heat flows from the surface into the top soil
layer and is removed from the surface by the same amount.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from nca.atmospheric_transfer import NeutralVapourTransfer, estimate_neutral_vapour_transfer
from nca.condensate_fate import SurfaceLiquidWaterState
from nca.layered_soil import LayeredSoilStep, SoilLayerProperties, SoilLayerState, advance_layered_soil
from nca.local_air import AirColumnProperties
from nca.surface_energy import SurfaceEnergyForcing, SurfaceEnergyStep, SurfaceThermalState, advance_surface_temperature
from nca.surface_mosaic import SurfacePatchElement
from nca.surface_patch import SurfacePatchState
from nca.vapour_thermodynamics import (
    AirMoistureDiagnostics, AirMoistureState, CondensationStep,
    diagnose_air_moisture, equilibrate_condensation, saturation_vapour_pressure_pa,
)
from nca.soil_surface_coupling import LATENT_HEAT_VAPORIZATION_WATER_J_KG


@dataclass(frozen=True)
class LayeredSoilMosaicPatch:
    surface: SurfacePatchElement
    soil_properties: tuple[SoilLayerProperties, ...]
    soil_states: tuple[SoilLayerState, ...]
    surface_soil_conductance_w_m2_k: float
    precipitation_rate_kg_m2_s: float
    wind_speed_m_s: float
    measurement_height_m: float

    def __post_init__(self) -> None:
        if len(self.soil_properties) < 2 or len(self.soil_properties) != len(self.soil_states):
            raise ValueError("each patch needs matching properties and states for at least two soil layers")
        if not isfinite(self.surface_soil_conductance_w_m2_k) or self.surface_soil_conductance_w_m2_k <= 0:
            raise ValueError("surface-soil conductance must be finite and positive")
        values = (self.precipitation_rate_kg_m2_s, self.wind_speed_m_s, self.measurement_height_m)
        if not all(isfinite(v) for v in values) or self.precipitation_rate_kg_m2_s < 0:
            raise ValueError("precipitation and transfer inputs must be finite; precipitation cannot be negative")
        if self.wind_speed_m_s <= 0 or self.measurement_height_m <= 0:
            raise ValueError("wind speed and measurement height must be positive")
        self.surface.properties.validate_state(self.surface.state)
        for p, s in zip(self.soil_properties, self.soil_states):
            if s.water_storage_kg_m2 > p.water_capacity_kg_m2:
                raise ValueError("soil layer water storage exceeds pore capacity")


@dataclass(frozen=True)
class LayeredSoilPatchForcing:
    patch_id: str
    direct_shortwave_w_m2: float
    diffuse_shortwave_w_m2: float
    downwelling_longwave_w_m2: float
    bottom_soil_heat_flux_w_m2: float = 0.0

    def __post_init__(self) -> None:
        vals = (self.direct_shortwave_w_m2, self.diffuse_shortwave_w_m2,
                self.downwelling_longwave_w_m2, self.bottom_soil_heat_flux_w_m2)
        if not self.patch_id or not all(isfinite(v) for v in vals):
            raise ValueError("forcing ID and fluxes must be valid")
        if min(vals[:3]) < 0:
            raise ValueError("incoming radiation cannot be negative")


@dataclass(frozen=True)
class LayeredSoilPatchExchange:
    patch_id: str
    patch_after: LayeredSoilMosaicPatch
    soil_step: LayeredSoilStep
    surface_energy_step: SurfaceEnergyStep
    vapour_transfer: NeutralVapourTransfer
    precipitation_kg_m2: float
    film_evaporation_kg_m2: float
    soil_evaporation_kg_m2: float
    actual_evaporation_kg_m2: float
    infiltration_kg_m2: float
    surface_runoff_kg_m2: float
    surface_to_soil_heat_j_m2: float


@dataclass(frozen=True)
class LayeredSoilMosaicAirStep:
    patches_after: tuple[LayeredSoilMosaicPatch, ...]
    patch_exchanges: tuple[LayeredSoilPatchExchange, ...]
    air_state_before: AirMoistureState
    air_state_after_sensible: AirMoistureState
    air_state_after: AirMoistureState
    moisture_before: AirMoistureDiagnostics
    moisture_after_sensible: AirMoistureDiagnostics
    condensation: CondensationStep
    area_weighted_evaporation_kg_m2: float
    area_weighted_sensible_heat_flux_w_m2: float
    area_weighted_surface_soil_heat_j_m2: float
    area_weighted_bottom_drainage_kg_m2: float
    area_weighted_surface_runoff_kg_m2: float
    water_balance_residual_kg_m2: float
    interface_energy_residual_j_m2: float


def advance_layered_soil_surface_mosaic(
    *,
    patches: tuple[LayeredSoilMosaicPatch, ...],
    forcings: tuple[LayeredSoilPatchForcing, ...],
    air_state: AirMoistureState,
    air_properties: AirColumnProperties,
    step_seconds: float,
    latent_heat_vaporization_j_kg: float = LATENT_HEAT_VAPORIZATION_WATER_J_KG,
    finalize_air_exchange: bool = True,
) -> LayeredSoilMosaicAirStep:
    if not patches:
        raise ValueError("at least one patch is required")
    if not isfinite(step_seconds) or step_seconds <= 0:
        raise ValueError("step_seconds must be finite and positive")
    if not isfinite(latent_heat_vaporization_j_kg) or latent_heat_vaporization_j_kg <= 0:
        raise ValueError("latent heat must be finite and positive")
    ids = [p.surface.patch_id for p in patches]
    fids = [f.patch_id for f in forcings]
    if len(set(ids)) != len(ids) or len(set(fids)) != len(fids) or set(ids) != set(fids):
        raise ValueError("patch and forcing IDs must be unique and match exactly")
    if abs(sum(p.surface.area_fraction for p in patches) - 1.0) > 1e-9:
        raise ValueError("patch area fractions must sum to one")

    moisture_before = diagnose_air_moisture(air_state, air_properties)
    forcing_map = {f.patch_id: f for f in forcings}
    exchanges = []
    after_patches = []
    weighted_evap = weighted_sensible = weighted_initial_water = 0.0
    weighted_precip = weighted_runoff = weighted_drainage = 0.0
    weighted_final_water = weighted_surface_soil_heat = 0.0

    for patch in patches:
        surf = patch.surface
        frac = surf.area_fraction
        transfer = estimate_neutral_vapour_transfer(
            surf.properties.transfer_properties(
                wind_speed_m_s=patch.wind_speed_m_s,
                measurement_height_m=patch.measurement_height_m,
                air_temperature_k=air_state.temperature_k,
            )
        )
        surface_vp = saturation_vapour_pressure_pa(surf.state.thermal.temperature_k)
        demand = (transfer.pressure_mass_transfer_coefficient_kg_m2_s_pa
                  * max(0.0, surface_vp - moisture_before.vapour_pressure_pa) * step_seconds)

        rain = patch.precipitation_rate_kg_m2_s * step_seconds
        film_initial = surf.state.liquid_water.storage_kg_m2
        film_available = film_initial + rain
        film_evap = min(film_available, demand)
        film_remaining = film_available - film_evap
        soil_demand = max(0.0, demand - film_evap)

        top = patch.soil_properties[0]
        top_room = top.water_capacity_kg_m2 - patch.soil_states[0].water_storage_kg_m2
        # Saturated conductivity is used only as an explicit upper bound on
        # this step's surface-to-soil infiltration, not as a full infiltration law.
        infiltration_offer = min(
            film_remaining,
            top.saturated_hydraulic_conductivity_m_s * 1000.0 * step_seconds,
            max(0.0, top_room),
        )
        film_after_infiltration = film_remaining - infiltration_offer
        film_capacity = surf.properties.liquid_water.retention_capacity_kg_m2
        surface_runoff = max(0.0, film_after_infiltration - film_capacity)
        film_after = min(film_capacity, film_after_infiltration)

        forcing = forcing_map[surf.patch_id]
        interface_flux = patch.surface_soil_conductance_w_m2_k * (
            surf.state.thermal.temperature_k - patch.soil_states[0].temperature_k
        )
        interface_energy = interface_flux * step_seconds
        soil_step = advance_layered_soil(
            properties=patch.soil_properties,
            states=patch.soil_states,
            elapsed_seconds=step_seconds,
            top_infiltration_kg_m2=infiltration_offer,
            top_evaporation_kg_m2=soil_demand,
            top_heat_flux_w_m2=interface_flux,
            bottom_heat_flux_w_m2=forcing.bottom_soil_heat_flux_w_m2,
        )
        soil_evap = soil_step.top_evaporation_kg_m2
        actual_evap = film_evap + soil_evap
        latent_flux = actual_evap * latent_heat_vaporization_j_kg / step_seconds
        surface_energy = advance_surface_temperature(
            surf.state.thermal, surf.properties.thermal,
            SurfaceEnergyForcing(
                direct_shortwave_w_m2=forcing.direct_shortwave_w_m2,
                diffuse_shortwave_w_m2=forcing.diffuse_shortwave_w_m2,
                downwelling_longwave_w_m2=forcing.downwelling_longwave_w_m2,
                air_temperature_k=air_state.temperature_k,
                latent_heat_flux_w_m2=latent_flux,
                ground_heat_flux_w_m2=interface_flux,
            ), step_seconds,
        )
        surface_after = SurfacePatchElement(
            surf.patch_id, frac, surf.properties,
            SurfacePatchState(
                SurfaceThermalState(surface_energy.temperature_after_k),
                SurfaceLiquidWaterState(film_after),
            ),
        )
        patch_after = LayeredSoilMosaicPatch(
            surface=surface_after,
            soil_properties=patch.soil_properties,
            soil_states=soil_step.states_after,
            surface_soil_conductance_w_m2_k=patch.surface_soil_conductance_w_m2_k,
            precipitation_rate_kg_m2_s=patch.precipitation_rate_kg_m2_s,
            wind_speed_m_s=patch.wind_speed_m_s,
            measurement_height_m=patch.measurement_height_m,
        )
        after_patches.append(patch_after)
        exchanges.append(LayeredSoilPatchExchange(
            surf.patch_id, patch_after, soil_step, surface_energy, transfer,
            rain, film_evap, soil_evap, actual_evap, soil_step.top_infiltration_kg_m2,
            surface_runoff, interface_energy,
        ))
        weighted_evap += frac * actual_evap
        weighted_sensible += frac * surface_energy.sensible_heat_flux_w_m2
        weighted_initial_water += frac * (sum(s.water_storage_kg_m2 for s in patch.soil_states) + film_initial)
        weighted_precip += frac * rain
        weighted_runoff += frac * surface_runoff
        weighted_drainage += frac * soil_step.bottom_drainage_kg_m2
        weighted_final_water += frac * (sum(s.water_storage_kg_m2 for s in soil_step.states_after) + film_after)
        weighted_surface_soil_heat += frac * interface_energy

    if finalize_air_exchange:
        air_sensible_energy = weighted_sensible * step_seconds
        air_temp = air_state.temperature_k + air_sensible_energy / air_properties.areal_heat_capacity_j_m2_k
        if not isfinite(air_temp) or air_temp <= 0:
            raise ValueError("sensible exchange produced non-physical air temperature")
        air_after_sensible = AirMoistureState(
            air_temp, air_state.water_vapour_kg_m2 + weighted_evap,
            air_state.liquid_condensate_kg_m2,
        )
        moisture_after_sensible = diagnose_air_moisture(air_after_sensible, air_properties)
        condensation = equilibrate_condensation(
            air_after_sensible, air_properties,
            latent_heat_vaporization_j_kg=latent_heat_vaporization_j_kg,
        )
        air_after = condensation.state_after
    else:
        # A coupled outer scheduler will combine all surface and canopy fluxes
        # before changing the shared air state exactly once.
        air_after_sensible = air_state
        moisture_after_sensible = moisture_before
        condensation = CondensationStep(
            air_state, air_state, moisture_before, moisture_before,
            0.0, 0.0, 0.0, 0.0,
        )
        air_after = air_state
    ledger_air_after = air_after if finalize_air_exchange else AirMoistureState(
        air_state.temperature_k,
        air_state.water_vapour_kg_m2 + weighted_evap,
        air_state.liquid_condensate_kg_m2,
    )
    initial_total = weighted_initial_water + air_state.water_vapour_kg_m2 + air_state.liquid_condensate_kg_m2
    final_total = weighted_final_water + ledger_air_after.water_vapour_kg_m2 + ledger_air_after.liquid_condensate_kg_m2
    # Evaporation is already represented by the matching increase in air vapour;
    # subtracting it again here would double-count this internal transfer.
    water_residual = initial_total + weighted_precip - weighted_runoff - weighted_drainage - final_total
    interface_residual = sum(
        p.surface.area_fraction * (
            e.surface_energy_step.ground_heat_flux_w_m2 * step_seconds
            - e.soil_step.top_heat_energy_j_m2
        ) for p, e in zip(patches, exchanges)
    )
    return LayeredSoilMosaicAirStep(
        tuple(after_patches), tuple(exchanges), air_state, air_after_sensible, air_after,
        moisture_before, moisture_after_sensible, condensation,
        weighted_evap, weighted_sensible, weighted_surface_soil_heat,
        weighted_drainage, weighted_runoff, water_residual, interface_residual,
    )
