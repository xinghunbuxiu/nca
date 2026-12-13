"""Coupled vertical canopy radiation, plant hydraulics and one shared air column.

Unlike PlantCohort.area_fraction (mutually exclusive ground occupancy), each
CanopyPlantLayer occupies the same ground control area and represents a
vertical canopy stratum. Soil uptake is allocated simultaneously across strata.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from math import isfinite

from nca.canopy_radiation import (
    CanopyOpticalLayer, CanopyRadiationStep, advance_canopy_shortwave,
)
from nca.layered_soil import (
    SoilLayerProperties, SoilLayerState, soil_pressure_head_and_conductivity,
)
from nca.local_air import AirColumnProperties
from nca.plant_hydraulics import (
    PlantHydraulicProperties, PlantState, PlantStep, advance_plant_spac,
)
from nca.vapour_thermodynamics import (
    AirMoistureDiagnostics, AirMoistureState, CondensationStep,
    diagnose_air_moisture, equilibrate_condensation,
)


@dataclass(frozen=True)
class CanopyPlantLayer:
    layer_id: str
    properties: PlantHydraulicProperties
    state: PlantState
    downwelling_longwave_w_m2: float

    def __post_init__(self) -> None:
        if not self.layer_id or not isfinite(self.downwelling_longwave_w_m2):
            raise ValueError("canopy plant layer ID and longwave forcing must be valid")
        if self.downwelling_longwave_w_m2 < 0:
            raise ValueError("downwelling longwave radiation cannot be negative")


@dataclass(frozen=True)
class CanopyPlantLayerExchange:
    layer_id: str
    plant_state_after: PlantState
    plant_step: PlantStep
    root_uptake_by_soil_layer_kg_m2: tuple[float, ...]
    absorbed_shortwave_from_canopy_j_m2_ground: float


@dataclass(frozen=True)
class CanopyPlantAirStep:
    radiation: CanopyRadiationStep
    layers_after: tuple[CanopyPlantLayer, ...]
    exchanges: tuple[CanopyPlantLayerExchange, ...]
    soil_states_after: tuple[SoilLayerState, ...]
    air_state_before: AirMoistureState
    air_state_after_leaf_sensible: AirMoistureState
    air_state_after: AirMoistureState
    moisture_before: AirMoistureDiagnostics
    moisture_after_leaf_sensible: AirMoistureDiagnostics
    condensation: CondensationStep
    root_uptake_by_soil_layer_kg_m2: tuple[float, ...]
    transpiration_kg_m2: float
    leaf_sensible_heat_j_m2: float
    leaf_latent_heat_j_m2: float
    leaf_shortwave_absorption_j_m2: float
    soil_water_residual_kg_m2: float
    plant_water_residual_kg_m2: float
    air_water_residual_kg_m2: float


def advance_canopy_plant_air(
    *,
    optical_layers_top_to_bottom: tuple[CanopyOpticalLayer, ...],
    plant_layers_top_to_bottom: tuple[CanopyPlantLayer, ...],
    soil_properties: tuple[SoilLayerProperties, ...],
    soil_states: tuple[SoilLayerState, ...],
    air_state: AirMoistureState,
    air_properties: AirColumnProperties,
    elapsed_seconds: float,
    direct_shortwave_w_m2: float,
    diffuse_shortwave_w_m2: float,
    latent_heat_vaporization_j_kg: float,
    finalize_air_exchange: bool = True,
    layer_air_states: tuple[AirMoistureState, ...] | None = None,
    layer_air_properties: tuple[AirColumnProperties, ...] | None = None,
) -> CanopyPlantAirStep:
    """Advance one vertical canopy over shared soil and a well-mixed air column.

    Canopy absorption is reported per ground area. It is converted to the
    leaf-model incident flux by dividing by LAI and leaf absorptance, because
    advance_plant_spac applies absorptance and LAI itself. Each canopy layer
    has its own plant water store and leaf temperature, but all layers share
    the same ground control area and compete for the same soil profile.
    """
    if not optical_layers_top_to_bottom or not plant_layers_top_to_bottom:
        raise ValueError("at least one optical and one plant canopy layer are required")
    if len(soil_properties) != len(soil_states) or len(soil_states) < 2:
        raise ValueError("a matching multi-layer soil profile is required")
    if not isfinite(elapsed_seconds) or elapsed_seconds <= 0:
        raise ValueError("elapsed_seconds must be finite and positive")
    if not isfinite(latent_heat_vaporization_j_kg) or latent_heat_vaporization_j_kg <= 0:
        raise ValueError("latent heat must be finite and positive")

    if layer_air_states is not None or layer_air_properties is not None:
        if layer_air_states is None or layer_air_properties is None:
            raise ValueError("layer air states and properties must be supplied together")
        if len(layer_air_states) != len(plant_layers_top_to_bottom) or len(layer_air_properties) != len(plant_layers_top_to_bottom):
            raise ValueError("each canopy plant layer must map to exactly one air layer")
        if finalize_air_exchange:
            raise ValueError("layer-local air mode requires deferred air finalization")

    optical_ids = [x.layer_id for x in optical_layers_top_to_bottom]
    plant_ids = [x.layer_id for x in plant_layers_top_to_bottom]
    if len(set(optical_ids)) != len(optical_ids) or len(set(plant_ids)) != len(plant_ids):
        raise ValueError("canopy layer IDs must be unique")
    if optical_ids != plant_ids:
        raise ValueError("optical and plant layers must have identical top-to-bottom IDs")
    for optical, plant in zip(optical_layers_top_to_bottom, plant_layers_top_to_bottom):
        p = plant.properties
        if abs(optical.leaf_area_index - p.leaf_area_index) > 1e-9:
            raise ValueError("optical-layer LAI must equal the plant layer LAI on ground-area basis")
        if abs(optical.leaf_shortwave_absorptance - p.leaf_shortwave_absorptance) > 1e-9:
            raise ValueError("optical and plant leaf shortwave absorptance must match")
        if len(p.root_fraction_by_layer) != len(soil_states):
            raise ValueError("each canopy layer root profile must match soil layers")
        if plant.state.stored_water_kg_m2 > p.plant_storage_capacity_kg_m2:
            raise ValueError("canopy plant storage exceeds configured capacity")

    radiation = advance_canopy_shortwave(
        layers_top_to_bottom=optical_layers_top_to_bottom,
        direct_shortwave_w_m2=direct_shortwave_w_m2,
        diffuse_shortwave_w_m2=diffuse_shortwave_w_m2,
    )
    moisture_before = diagnose_air_moisture(air_state, air_properties)

    # Root requests are based on the same initial soil and plant states.
    requests = [[0.0 for _ in soil_states] for _ in plant_layers_top_to_bottom]
    for j, layer in enumerate(plant_layers_top_to_bottom):
        p = layer.properties
        fraction = layer.state.stored_water_kg_m2 / p.plant_storage_capacity_kg_m2
        plant_head = p.plant_water_potential_dry_m + fraction * (
            p.plant_water_potential_full_m - p.plant_water_potential_dry_m
        )
        room = p.plant_storage_capacity_kg_m2 - layer.state.stored_water_kg_m2
        for i, (soil_p, soil_s) in enumerate(zip(soil_properties, soil_states)):
            soil_head, _ = soil_pressure_head_and_conductivity(
                soil_s.water_storage_kg_m2, soil_p
            )
            residual = soil_p.residual_water_content * soil_p.thickness_m * 1000.0
            available = max(0.0, soil_s.water_storage_kg_m2 - residual)
            offer = (p.root_soil_conductance_kg_m2_s_m_per_layer[i]
                     * p.root_fraction_by_layer[i]
                     * max(0.0, soil_head - plant_head) * elapsed_seconds)
            requests[j][i] = min(offer, room, available)

        total = sum(requests[j])
        if total > room and total > 0:
            scale = room / total
            requests[j] = [v * scale for v in requests[j]]

    allocations = [[0.0 for _ in soil_states] for _ in plant_layers_top_to_bottom]
    layer_uptake = []
    soil_after = []
    for i, (soil_p, soil_s) in enumerate(zip(soil_properties, soil_states)):
        residual = soil_p.residual_water_content * soil_p.thickness_m * 1000.0
        available = max(0.0, soil_s.water_storage_kg_m2 - residual)
        requested = sum(requests[j][i] for j in range(len(requests)))
        taken = min(available, requested)
        scale = 0.0 if requested == 0 else taken / requested
        for j in range(len(requests)):
            allocations[j][i] = requests[j][i] * scale
        layer_uptake.append(taken)
        soil_after.append(replace(soil_s, water_storage_kg_m2=soil_s.water_storage_kg_m2 - taken))

    exchanges = []
    layers_after = []
    total_transpiration = total_sensible = total_latent = total_shortwave = 0.0
    total_plant_residual = 0.0
    for j, (optical, layer, optical_exchange) in enumerate(zip(
        optical_layers_top_to_bottom, plant_layers_top_to_bottom, radiation.layer_exchanges
    )):
        p = layer.properties
        uptake = tuple(allocations[j])
        uptake_total = sum(uptake)
        plant_with_uptake = PlantState(
            layer.state.stored_water_kg_m2 + uptake_total,
            layer.state.leaf_temperature_k,
        )
        no_root = replace(
            p,
            root_soil_conductance_kg_m2_s_m_per_layer=tuple(0.0 for _ in p.root_fraction_by_layer),
        )
        absorbed_ground_flux = optical_exchange.total_absorbed_w_m2_ground
        if p.leaf_area_index == 0:
            raise ValueError("plant canopy layers require positive LAI")
        if p.leaf_shortwave_absorptance == 0:
            incident_per_leaf = 0.0
        else:
            incident_per_leaf = absorbed_ground_flux / (
                p.leaf_area_index * p.leaf_shortwave_absorptance
            )
        local_air_state = air_state if layer_air_states is None else layer_air_states[j]
        local_air_properties = air_properties if layer_air_properties is None else layer_air_properties[j]
        plant_step = advance_plant_spac(
            properties=no_root,
            plant_state=plant_with_uptake,
            soil_properties=soil_properties,
            soil_states=tuple(soil_after),
            air_state=local_air_state,
            air_properties=local_air_properties,
            elapsed_seconds=elapsed_seconds,
            absorbed_shortwave_w_m2_leaf=incident_per_leaf,
            downwelling_longwave_w_m2=layer.downwelling_longwave_w_m2,
            air_temperature_k=local_air_state.temperature_k,
            step_latent_heat_j_kg=latent_heat_vaporization_j_kg,
        )
        after = CanopyPlantLayer(
            layer.layer_id, p, plant_step.plant_state_after,
            layer.downwelling_longwave_w_m2,
        )
        layers_after.append(after)
        exchanges.append(CanopyPlantLayerExchange(
            layer.layer_id, plant_step.plant_state_after, plant_step, uptake,
            plant_step.leaf_absorbed_shortwave_j_m2_ground,
        ))
        total_transpiration += plant_step.transpiration_kg_m2
        total_sensible += plant_step.leaf_sensible_heat_j_m2_ground
        total_latent += plant_step.leaf_latent_heat_j_m2_ground
        total_shortwave += plant_step.leaf_absorbed_shortwave_j_m2_ground
        total_plant_residual += plant_step.plant_water_residual_kg_m2

    # All leaf sensible heat and transpired vapour enter the shared air once.
    if finalize_air_exchange:
        air_temperature_after_sensible = (
            air_state.temperature_k
            + total_sensible / air_properties.areal_heat_capacity_j_m2_k
        )
        if not isfinite(air_temperature_after_sensible) or not 273.15 <= air_temperature_after_sensible <= 323.15:
            raise ValueError("leaf sensible exchange moved air outside the liquid-water model range")
        air_after_sensible = AirMoistureState(
            air_temperature_after_sensible,
            air_state.water_vapour_kg_m2 + total_transpiration,
            air_state.liquid_condensate_kg_m2,
        )
        moisture_after_sensible = diagnose_air_moisture(air_after_sensible, air_properties)
        condensation = equilibrate_condensation(
            air_after_sensible, air_properties,
            latent_heat_vaporization_j_kg=latent_heat_vaporization_j_kg,
        )
        air_after = condensation.state_after
    else:
        # The unified scheduler applies combined surface+canopy fluxes once.
        air_after_sensible = air_state
        moisture_after_sensible = moisture_before
        condensation = CondensationStep(
            air_state, air_state, moisture_before, moisture_before,
            0.0, 0.0, 0.0, 0.0,
        )
        air_after = air_state

    soil_residual = (
        sum(s.water_storage_kg_m2 for s in soil_states)
        - sum(s.water_storage_kg_m2 for s in soil_after)
        - sum(layer_uptake)
    )
    initial_plant = sum(x.state.stored_water_kg_m2 for x in plant_layers_top_to_bottom)
    final_plant = sum(x.state.stored_water_kg_m2 for x in layers_after)
    plant_residual = initial_plant + sum(layer_uptake) - total_transpiration - final_plant
    ledger_air_after = air_after if finalize_air_exchange else AirMoistureState(
        air_state.temperature_k,
        air_state.water_vapour_kg_m2 + total_transpiration,
        air_state.liquid_condensate_kg_m2,
    )
    air_water_residual = (
        air_state.water_vapour_kg_m2 + air_state.liquid_condensate_kg_m2
        + total_transpiration
        - ledger_air_after.water_vapour_kg_m2 - ledger_air_after.liquid_condensate_kg_m2
    )
    return CanopyPlantAirStep(
        radiation, tuple(layers_after), tuple(exchanges), tuple(soil_after),
        air_state, air_after_sensible, air_after, moisture_before,
        moisture_after_sensible, condensation, tuple(layer_uptake),
        total_transpiration, total_sensible, total_latent, total_shortwave,
        soil_residual, plant_residual, air_water_residual,
    )
