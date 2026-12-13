"""Single-step scheduler for heterogeneous soil/surface patches and vertical canopies.

Submodels calculate local exchanges against the same initial shared-air state.
Their air updates are deferred; this scheduler aggregates all fluxes and
updates/condenses the shared air column exactly once.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from nca.canopy_radiation import CanopyOpticalLayer
from nca.canopy_plant_air import (
    CanopyPlantAirStep, CanopyPlantLayer, advance_canopy_plant_air,
)
from nca.layered_soil_surface_mosaic import (
    LayeredSoilMosaicPatch, LayeredSoilMosaicAirStep,
    LayeredSoilPatchForcing, advance_layered_soil_surface_mosaic,
)
from nca.local_air import AirColumnProperties
from nca.vapour_thermodynamics import (
    AirMoistureDiagnostics, AirMoistureState, CondensationStep,
    diagnose_air_moisture, equilibrate_condensation,
)


@dataclass(frozen=True)
class CanopyPatchSystem:
    patch_id: str
    optical_layers_top_to_bottom: tuple[CanopyOpticalLayer, ...]
    plant_layers_top_to_bottom: tuple[CanopyPlantLayer, ...]
    direct_shortwave_w_m2: float
    diffuse_shortwave_w_m2: float

    def __post_init__(self) -> None:
        if not self.patch_id or not self.optical_layers_top_to_bottom or not self.plant_layers_top_to_bottom:
            raise ValueError("canopy patch requires an ID and non-empty optical and plant layers")
        if not all(isfinite(v) and v >= 0 for v in (
            self.direct_shortwave_w_m2, self.diffuse_shortwave_w_m2
        )):
            raise ValueError("canopy shortwave forcing must be finite and non-negative")


@dataclass(frozen=True)
class UnifiedPatchExchange:
    patch_id: str
    surface_exchange: object
    canopy_step: CanopyPlantAirStep | None


@dataclass(frozen=True)
class UnifiedEnvironmentStep:
    patches_after: tuple[LayeredSoilMosaicPatch, ...]
    canopy_systems_after: tuple[CanopyPatchSystem, ...]
    patch_exchanges: tuple[UnifiedPatchExchange, ...]
    air_state_before: AirMoistureState
    air_state_after_sensible_and_vapour: AirMoistureState
    air_state_after: AirMoistureState
    moisture_before: AirMoistureDiagnostics
    moisture_after_sensible_and_vapour: AirMoistureDiagnostics
    condensation: CondensationStep
    area_weighted_surface_evaporation_kg_m2: float
    area_weighted_plant_transpiration_kg_m2: float
    area_weighted_total_vapour_input_kg_m2: float
    area_weighted_surface_sensible_energy_j_m2: float
    area_weighted_leaf_sensible_energy_j_m2: float
    total_sensible_energy_to_air_j_m2: float
    area_weighted_leaf_latent_energy_j_m2: float
    total_precipitation_kg_m2: float
    total_surface_runoff_kg_m2: float
    total_bottom_drainage_kg_m2: float
    water_balance_residual_kg_m2: float
    air_water_balance_residual_kg_m2: float


def advance_unified_environment(
    *,
    patches: tuple[LayeredSoilMosaicPatch, ...],
    surface_forcings: tuple[LayeredSoilPatchForcing, ...],
    canopy_systems: tuple[CanopyPatchSystem, ...],
    air_state: AirMoistureState,
    air_properties: AirColumnProperties,
    step_seconds: float,
    latent_heat_vaporization_j_kg: float,
) -> UnifiedEnvironmentStep:
    """Advance one ground-area domain; bare patches omit a canopy system.

    Operator order is explicit: (1) surface rainfall/film evaporation,
    infiltration, soil evaporation, layered soil heat/water; (2) canopy root
    uptake from the resulting soil state and plant transpiration; (3) one
    area-weighted shared-air sensible/vapour update; (4) one condensation
    equilibrium. All submodels use the same initial air state for transfer
    diagnostics during this split step.
    """
    if not patches or not isfinite(step_seconds) or step_seconds <= 0:
        raise ValueError("patches and a finite positive timestep are required")
    if not isfinite(latent_heat_vaporization_j_kg) or latent_heat_vaporization_j_kg <= 0:
        raise ValueError("latent heat must be finite and positive")
    patch_ids = [p.surface.patch_id for p in patches]
    canopy_ids = [c.patch_id for c in canopy_systems]
    if len(set(patch_ids)) != len(patch_ids) or len(set(canopy_ids)) != len(canopy_ids):
        raise ValueError("patch and canopy IDs must be unique")
    if not set(canopy_ids).issubset(set(patch_ids)):
        raise ValueError("every canopy system must map to an existing surface patch")
    if abs(sum(p.surface.area_fraction for p in patches) - 1.0) > 1e-9:
        raise ValueError("surface patch area fractions must sum to one")

    surface_step: LayeredSoilMosaicAirStep = advance_layered_soil_surface_mosaic(
        patches=patches,
        forcings=surface_forcings,
        air_state=air_state,
        air_properties=air_properties,
        step_seconds=step_seconds,
        latent_heat_vaporization_j_kg=latent_heat_vaporization_j_kg,
        finalize_air_exchange=False,
    )
    surface_after = {p.surface.patch_id: p for p in surface_step.patches_after}
    original = {p.surface.patch_id: p for p in patches}
    canopy_map = {c.patch_id: c for c in canopy_systems}

    canopy_steps: dict[str, CanopyPlantAirStep] = {}
    canopy_after: dict[str, CanopyPatchSystem] = {}
    weighted_transpiration = weighted_leaf_sensible = weighted_leaf_latent = 0.0
    for patch_id, system in canopy_map.items():
        patch = surface_after[patch_id]
        frac = original[patch_id].surface.area_fraction
        step = advance_canopy_plant_air(
            optical_layers_top_to_bottom=system.optical_layers_top_to_bottom,
            plant_layers_top_to_bottom=system.plant_layers_top_to_bottom,
            soil_properties=patch.soil_properties,
            soil_states=patch.soil_states,
            air_state=air_state,
            air_properties=air_properties,
            elapsed_seconds=step_seconds,
            direct_shortwave_w_m2=system.direct_shortwave_w_m2,
            diffuse_shortwave_w_m2=system.diffuse_shortwave_w_m2,
            latent_heat_vaporization_j_kg=latent_heat_vaporization_j_kg,
            finalize_air_exchange=False,
        )
        canopy_steps[patch_id] = step
        canopy_after[patch_id] = CanopyPatchSystem(
            patch_id, system.optical_layers_top_to_bottom, step.layers_after,
            system.direct_shortwave_w_m2, system.diffuse_shortwave_w_m2,
        )
        surface_after[patch_id] = LayeredSoilMosaicPatch(
            surface=patch.surface,
            soil_properties=patch.soil_properties,
            soil_states=step.soil_states_after,
            surface_soil_conductance_w_m2_k=patch.surface_soil_conductance_w_m2_k,
            precipitation_rate_kg_m2_s=patch.precipitation_rate_kg_m2_s,
            wind_speed_m_s=patch.wind_speed_m_s,
            measurement_height_m=patch.measurement_height_m,
        )
        weighted_transpiration += frac * step.transpiration_kg_m2
        weighted_leaf_sensible += frac * step.leaf_sensible_heat_j_m2
        weighted_leaf_latent += frac * step.leaf_latent_heat_j_m2

    weighted_surface_evap = surface_step.area_weighted_evaporation_kg_m2
    total_vapour = weighted_surface_evap + weighted_transpiration
    surface_sensible_energy = (
        surface_step.area_weighted_sensible_heat_flux_w_m2 * step_seconds
    )
    total_sensible = surface_sensible_energy + weighted_leaf_sensible
    air_temperature = air_state.temperature_k + (
        total_sensible / air_properties.areal_heat_capacity_j_m2_k
    )
    if not isfinite(air_temperature) or not 273.15 <= air_temperature <= 323.15:
        raise ValueError("combined sensible exchange moved air outside the liquid-water model range")
    air_after_sensible = AirMoistureState(
        air_temperature,
        air_state.water_vapour_kg_m2 + total_vapour,
        air_state.liquid_condensate_kg_m2,
    )
    moisture_before = diagnose_air_moisture(air_state, air_properties)
    moisture_after = diagnose_air_moisture(air_after_sensible, air_properties)
    condensation = equilibrate_condensation(
        air_after_sensible, air_properties,
        latent_heat_vaporization_j_kg=latent_heat_vaporization_j_kg,
    )
    air_after = condensation.state_after

    final_patches = tuple(surface_after[p.surface.patch_id] for p in patches)
    final_canopies = tuple(canopy_after[c.patch_id] for c in canopy_systems)
    exchanges = tuple(
        UnifiedPatchExchange(
            p.surface.patch_id,
            next(e for e in surface_step.patch_exchanges if e.patch_id == p.surface.patch_id),
            canopy_steps.get(p.surface.patch_id),
        ) for p in patches
    )

    initial_plant_water = sum(
        original[c.patch_id].surface.area_fraction
        * sum(layer.state.stored_water_kg_m2 for layer in c.plant_layers_top_to_bottom)
        for c in canopy_systems
    )
    final_plant_water = sum(
        original[c.patch_id].surface.area_fraction
        * sum(layer.state.stored_water_kg_m2 for layer in canopy_after[c.patch_id].plant_layers_top_to_bottom)
        for c in canopy_systems
    )
    initial_surface_soil = sum(
        p.surface.area_fraction * (
            sum(s.water_storage_kg_m2 for s in p.soil_states)
            + p.surface.state.liquid_water.storage_kg_m2
        ) for p in patches
    )
    final_surface_soil = sum(
        p.surface.area_fraction * (
            sum(s.water_storage_kg_m2 for s in surface_after[p.surface.patch_id].soil_states)
            + surface_after[p.surface.patch_id].surface.state.liquid_water.storage_kg_m2
        ) for p in patches
    )
    initial_water = (
        initial_surface_soil + initial_plant_water
        + air_state.water_vapour_kg_m2 + air_state.liquid_condensate_kg_m2
    )
    final_water = (
        final_surface_soil + final_plant_water
        + air_after.water_vapour_kg_m2 + air_after.liquid_condensate_kg_m2
    )
    total_precip = sum(
        p.surface.area_fraction * e.precipitation_kg_m2
        for p, e in zip(patches, surface_step.patch_exchanges)
    )
    total_runoff = surface_step.area_weighted_surface_runoff_kg_m2
    total_drainage = surface_step.area_weighted_bottom_drainage_kg_m2
    water_residual = initial_water + total_precip - total_runoff - total_drainage - final_water
    air_water_residual = (
        air_state.water_vapour_kg_m2 + air_state.liquid_condensate_kg_m2
        + total_vapour
        - air_after.water_vapour_kg_m2 - air_after.liquid_condensate_kg_m2
    )
    return UnifiedEnvironmentStep(
        final_patches, final_canopies, exchanges, air_state, air_after_sensible,
        air_after, moisture_before, moisture_after, condensation,
        weighted_surface_evap, weighted_transpiration, total_vapour,
        surface_sensible_energy, weighted_leaf_sensible, total_sensible,
        weighted_leaf_latent, total_precip, total_runoff, total_drainage,
        water_residual, air_water_residual,
    )
