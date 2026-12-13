"""Unified soil/surface/canopy scheduler with vertically stratified air.

Surface exchange is assigned to the lowest air layer. Each canopy stratum
exchanges with its explicitly mapped air layer. The stratified air solver then
performs adjacent-layer transport and layer-local condensation once.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from nca.canopy_plant_air import CanopyPlantAirStep, CanopyPlantLayer, advance_canopy_plant_air
from nca.canopy_radiation import CanopyOpticalLayer
from nca.layered_soil_surface_mosaic import (
    LayeredSoilMosaicPatch, LayeredSoilMosaicAirStep, LayeredSoilPatchForcing,
    advance_layered_soil_surface_mosaic,
)
from nca.local_air import AirColumnProperties
from nca.stratified_air import (
    AirLayer, AirLayerExchange, AirLayerSource, StratifiedAirStep,
    advance_stratified_air,
)
from nca.unified_environment import CanopyPatchSystem
from nca.vapour_thermodynamics import AirMoistureState


@dataclass(frozen=True)
class StratifiedCanopyPatchSystem:
    canopy: CanopyPatchSystem
    air_layer_ids_top_to_bottom: tuple[str, ...]

    def __post_init__(self) -> None:
        if len(self.air_layer_ids_top_to_bottom) != len(self.canopy.plant_layers_top_to_bottom):
            raise ValueError("each canopy stratum must map to one air layer")
        if not self.air_layer_ids_top_to_bottom or len(set(self.air_layer_ids_top_to_bottom)) != len(self.air_layer_ids_top_to_bottom):
            raise ValueError("canopy-to-air mapping must be non-empty and unique within a canopy")


@dataclass(frozen=True)
class StratifiedPatchExchange:
    patch_id: str
    surface_exchange: object
    canopy_step: CanopyPlantAirStep | None


@dataclass(frozen=True)
class StratifiedEnvironmentStep:
    patches_after: tuple[LayeredSoilMosaicPatch, ...]
    canopy_systems_after: tuple[StratifiedCanopyPatchSystem, ...]
    patch_exchanges: tuple[StratifiedPatchExchange, ...]
    air_step: StratifiedAirStep
    area_weighted_surface_evaporation_kg_m2: float
    area_weighted_plant_transpiration_kg_m2: float
    area_weighted_total_sensible_source_j_m2: float
    total_precipitation_kg_m2: float
    total_surface_runoff_kg_m2: float
    total_bottom_drainage_kg_m2: float
    water_balance_residual_kg_m2: float


def advance_stratified_environment(
    *,
    patches: tuple[LayeredSoilMosaicPatch, ...],
    surface_forcings: tuple[LayeredSoilPatchForcing, ...],
    canopy_systems: tuple[StratifiedCanopyPatchSystem, ...],
    air_layers_bottom_to_top: tuple[AirLayer, ...],
    adjacent_air_exchanges: tuple[AirLayerExchange, ...],
    step_seconds: float,
    latent_heat_vaporization_j_kg: float,
) -> StratifiedEnvironmentStep:
    """Advance surface, shared soil, canopy and vertically resolved air.

    The surface/soil submodel runs first against the bottom air layer. Root
    competition among canopy strata remains simultaneous within each patch.
    Leaf exchange uses each mapped air layer's local temperature and humidity.
    Area-weighted local sources are then committed to the air column once.
    """
    if not patches or not air_layers_bottom_to_top:
        raise ValueError("surface patches and air layers are required")
    if not isfinite(step_seconds) or step_seconds <= 0:
        raise ValueError("step_seconds must be finite and positive")
    if not isfinite(latent_heat_vaporization_j_kg) or latent_heat_vaporization_j_kg <= 0:
        raise ValueError("latent heat must be finite and positive")
    patch_ids = [p.surface.patch_id for p in patches]
    canopy_ids = [c.canopy.patch_id for c in canopy_systems]
    air_ids = [a.layer_id for a in air_layers_bottom_to_top]
    if len(set(patch_ids)) != len(patch_ids) or len(set(canopy_ids)) != len(canopy_ids):
        raise ValueError("surface and canopy patch IDs must be unique")
    if len(set(air_ids)) != len(air_ids):
        raise ValueError("air-layer IDs must be unique")
    if not set(canopy_ids).issubset(set(patch_ids)):
        raise ValueError("every canopy system must map to an existing surface patch")
    if abs(sum(p.surface.area_fraction for p in patches) - 1.0) > 1e-9:
        raise ValueError("surface patch area fractions must sum to one")
    air_by_id = {a.layer_id: a for a in air_layers_bottom_to_top}
    for system in canopy_systems:
        if not set(system.air_layer_ids_top_to_bottom).issubset(air_by_id):
            raise ValueError("canopy mapping references an unknown air layer")

    bottom_air = air_layers_bottom_to_top[0]
    surface_step: LayeredSoilMosaicAirStep = advance_layered_soil_surface_mosaic(
        patches=patches,
        forcings=surface_forcings,
        air_state=bottom_air.state,
        air_properties=bottom_air.properties,
        step_seconds=step_seconds,
        latent_heat_vaporization_j_kg=latent_heat_vaporization_j_kg,
        finalize_air_exchange=False,
    )
    surface_after = {p.surface.patch_id: p for p in surface_step.patches_after}
    original = {p.surface.patch_id: p for p in patches}
    surface_exchange_by_id = {e.patch_id: e for e in surface_step.patch_exchanges}

    source_heat = {key: 0.0 for key in air_ids}
    source_vapour = {key: 0.0 for key in air_ids}
    weighted_surface_evap = 0.0
    weighted_plant_transpiration = 0.0
    weighted_sensible = 0.0

    for patch in patches:
        frac = patch.surface.area_fraction
        exchange = surface_exchange_by_id[patch.surface.patch_id]
        weighted_surface_evap += frac * exchange.actual_evaporation_kg_m2
        surface_heat = frac * exchange.surface_energy_step.sensible_heat_flux_w_m2 * step_seconds
        source_heat[bottom_air.layer_id] += surface_heat
        source_vapour[bottom_air.layer_id] += frac * exchange.actual_evaporation_kg_m2
        weighted_sensible += surface_heat

    canopy_after = []
    canopy_steps_by_id = {}
    for mapped in canopy_systems:
        system = mapped.canopy
        patch_id = system.patch_id
        patch = surface_after[patch_id]
        frac = original[patch_id].surface.area_fraction
        local_air = tuple(air_by_id[key] for key in mapped.air_layer_ids_top_to_bottom)
        canopy_step = advance_canopy_plant_air(
            optical_layers_top_to_bottom=system.optical_layers_top_to_bottom,
            plant_layers_top_to_bottom=system.plant_layers_top_to_bottom,
            soil_properties=patch.soil_properties,
            soil_states=patch.soil_states,
            air_state=bottom_air.state,
            air_properties=bottom_air.properties,
            elapsed_seconds=step_seconds,
            direct_shortwave_w_m2=system.direct_shortwave_w_m2,
            diffuse_shortwave_w_m2=system.diffuse_shortwave_w_m2,
            latent_heat_vaporization_j_kg=latent_heat_vaporization_j_kg,
            finalize_air_exchange=False,
            layer_air_states=tuple(x.state for x in local_air),
            layer_air_properties=tuple(x.properties for x in local_air),
        )
        canopy_steps_by_id[patch_id] = canopy_step
        canopy_after.append(StratifiedCanopyPatchSystem(
            CanopyPatchSystem(
                patch_id, system.optical_layers_top_to_bottom,
                canopy_step.layers_after, system.direct_shortwave_w_m2,
                system.diffuse_shortwave_w_m2,
            ),
            mapped.air_layer_ids_top_to_bottom,
        ))
        # The canopy model already resolves root competition simultaneously
        # among strata within this patch; only its local leaf-air exchanges
        # are routed to their corresponding air control volumes.
        for mapped_air_id, layer_exchange in zip(
            mapped.air_layer_ids_top_to_bottom, canopy_step.exchanges
        ):
            plant_step = layer_exchange.plant_step
            local_vapour = frac * plant_step.transpiration_kg_m2
            local_heat = frac * plant_step.leaf_sensible_heat_j_m2_ground
            source_vapour[mapped_air_id] += local_vapour
            source_heat[mapped_air_id] += local_heat
            weighted_plant_transpiration += local_vapour
            weighted_sensible += local_heat

        surface_after[patch_id] = type(patch)(
            surface=patch.surface,
            soil_properties=patch.soil_properties,
            soil_states=canopy_step.soil_states_after,
            surface_soil_conductance_w_m2_k=patch.surface_soil_conductance_w_m2_k,
            precipitation_rate_kg_m2_s=patch.precipitation_rate_kg_m2_s,
            wind_speed_m_s=patch.wind_speed_m_s,
            measurement_height_m=patch.measurement_height_m,
        )

    sources = tuple(
        AirLayerSource(key, source_heat[key], source_vapour[key])
        for key in air_ids
    )
    air_step = advance_stratified_air(
        layers_bottom_to_top=air_layers_bottom_to_top,
        adjacent_exchanges=adjacent_air_exchanges,
        local_sources=sources,
        elapsed_seconds=step_seconds,
        latent_heat_vaporization_j_kg=latent_heat_vaporization_j_kg,
    )

    initial_plant = sum(
        original[c.canopy.patch_id].surface.area_fraction
        * sum(x.state.stored_water_kg_m2 for x in c.canopy.plant_layers_top_to_bottom)
        for c in canopy_systems
    )
    final_plant = sum(
        original[c.canopy.patch_id].surface.area_fraction
        * sum(x.state.stored_water_kg_m2 for x in c.canopy.plant_layers_top_to_bottom)
        for c in canopy_after
    )
    initial_land = sum(
        p.surface.area_fraction * (
            sum(x.water_storage_kg_m2 for x in p.soil_states)
            + p.surface.state.liquid_water.storage_kg_m2
        ) for p in patches
    )
    final_land = sum(
        p.surface.area_fraction * (
            sum(x.water_storage_kg_m2 for x in surface_after[p.surface.patch_id].soil_states)
            + surface_after[p.surface.patch_id].surface.state.liquid_water.storage_kg_m2
        ) for p in patches
    )
    initial_air_water = sum(
        x.state.water_vapour_kg_m2 + x.state.liquid_condensate_kg_m2
        for x in air_layers_bottom_to_top
    )
    final_air_water = sum(
        x.state.water_vapour_kg_m2 + x.state.liquid_condensate_kg_m2
        for x in air_step.layers_after
    )
    precipitation = sum(
        p.surface.area_fraction * surface_exchange_by_id[p.surface.patch_id].precipitation_kg_m2
        for p in patches
    )
    runoff = sum(
        p.surface.area_fraction * surface_exchange_by_id[p.surface.patch_id].surface_runoff_kg_m2
        for p in patches
    )
    drainage = sum(
        p.surface.area_fraction * surface_exchange_by_id[p.surface.patch_id].soil_step.bottom_drainage_kg_m2
        for p in patches
    )
    initial_water = initial_land + initial_plant + initial_air_water
    final_water = final_land + final_plant + final_air_water
    water_residual = initial_water + precipitation - runoff - drainage - final_water
    return StratifiedEnvironmentStep(
        tuple(surface_after[p.surface.patch_id] for p in patches),
        tuple(canopy_after),
        tuple(StratifiedPatchExchange(
            p.surface.patch_id, surface_exchange_by_id[p.surface.patch_id],
            canopy_steps_by_id.get(p.surface.patch_id),
        ) for p in patches),
        air_step, weighted_surface_evap, weighted_plant_transpiration,
        weighted_sensible, precipitation, runoff, drainage, water_residual,
    )
