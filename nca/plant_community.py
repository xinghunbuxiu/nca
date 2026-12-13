"""Simultaneous multi-cohort plant competition for shared layered soil and air.

Cohort states and hydraulic/leaf parameters are expressed per unit occupied
cohort ground area. Cohort area fractions convert their fluxes and stores to
the shared patch ground-area basis. Root requests are calculated from the same
pre-step soil state and allocated simultaneously, avoiding iteration-order
advantages. The shared air moisture state is updated once after aggregation.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from math import isfinite

from nca.layered_soil import SoilLayerProperties, SoilLayerState, soil_pressure_head_and_conductivity
from nca.local_air import AirColumnProperties
from nca.plant_hydraulics import PlantHydraulicProperties, PlantState, PlantStep, advance_plant_spac
from nca.vapour_thermodynamics import AirMoistureState


@dataclass(frozen=True)
class PlantCohort:
    cohort_id: str
    area_fraction: float
    properties: PlantHydraulicProperties
    state: PlantState

    def __post_init__(self) -> None:
        if not self.cohort_id or not isfinite(self.area_fraction) or not 0 < self.area_fraction <= 1:
            raise ValueError("cohort ID and area fraction must be valid")


@dataclass(frozen=True)
class PlantCohortForcing:
    cohort_id: str
    incoming_shortwave_w_m2_leaf: float
    downwelling_longwave_w_m2: float

    def __post_init__(self) -> None:
        if (not self.cohort_id or
                not all(isfinite(v) for v in (self.incoming_shortwave_w_m2_leaf,
                                              self.downwelling_longwave_w_m2)) or
                min(self.incoming_shortwave_w_m2_leaf,
                    self.downwelling_longwave_w_m2) < 0):
            raise ValueError("cohort radiation forcing must be finite and non-negative")


@dataclass(frozen=True)
class PlantCohortExchange:
    cohort_id: str
    cohort_after: PlantCohort
    plant_step: PlantStep
    root_uptake_patch_basis_kg_m2: float
    transpiration_patch_basis_kg_m2: float


@dataclass(frozen=True)
class PlantCommunityStep:
    soil_states_after: tuple[SoilLayerState, ...]
    cohorts_after: tuple[PlantCohort, ...]
    exchanges: tuple[PlantCohortExchange, ...]
    air_state_before: AirMoistureState
    air_state_after: AirMoistureState
    root_uptake_by_layer_patch_basis_kg_m2: tuple[float, ...]
    area_weighted_transpiration_kg_m2: float
    area_weighted_leaf_shortwave_j_m2: float
    area_weighted_leaf_net_longwave_j_m2: float
    area_weighted_leaf_sensible_heat_j_m2: float
    area_weighted_leaf_latent_heat_j_m2: float
    soil_water_residual_kg_m2: float
    plant_water_residual_kg_m2: float
    air_water_gain_kg_m2: float


def advance_plant_community(
    *,
    cohorts: tuple[PlantCohort, ...],
    forcings: tuple[PlantCohortForcing, ...],
    soil_properties: tuple[SoilLayerProperties, ...],
    soil_states: tuple[SoilLayerState, ...],
    air_state: AirMoistureState,
    air_properties: AirColumnProperties,
    elapsed_seconds: float,
    air_temperature_k: float,
    step_latent_heat_j_kg: float,
) -> PlantCommunityStep:
    """Advance competing plant cohorts against one shared soil profile.

    Root demands are simultaneous offers computed against the same initial
    soil water potentials. If their sum exceeds a layer's extractable water,
    each cohort receives the same proportional reduction in that layer.
    After uptake allocation, each cohort independently computes leaf demand
    and energy, while a single area-weighted vapour increment updates the air.
    """
    if not cohorts or len(soil_properties) < 2 or len(soil_properties) != len(soil_states):
        raise ValueError("a community and matching multi-layer soil profile are required")
    if not isfinite(elapsed_seconds) or elapsed_seconds <= 0:
        raise ValueError("elapsed_seconds must be finite and positive")
    ids = [c.cohort_id for c in cohorts]
    fids = [f.cohort_id for f in forcings]
    if len(set(ids)) != len(ids) or len(set(fids)) != len(fids) or set(ids) != set(fids):
        raise ValueError("cohort and forcing IDs must be unique and match exactly")
    if sum(c.area_fraction for c in cohorts) > 1.0 + 1e-9:
        raise ValueError("cohort area fractions cannot exceed the shared patch area")
    for cohort in cohorts:
        if len(cohort.properties.root_fraction_by_layer) != len(soil_states):
            raise ValueError("each cohort root profile must match the shared soil layers")
        if cohort.state.stored_water_kg_m2 > cohort.properties.plant_storage_capacity_kg_m2:
            raise ValueError("cohort plant storage exceeds its capacity")

    forcing_by_id = {f.cohort_id: f for f in forcings}
    layer_requests = [[0.0 for _ in soil_states] for _ in cohorts]
    for j, cohort in enumerate(cohorts):
        p = cohort.properties
        fraction = cohort.state.stored_water_kg_m2 / p.plant_storage_capacity_kg_m2
        plant_head = p.plant_water_potential_dry_m + fraction * (
            p.plant_water_potential_full_m - p.plant_water_potential_dry_m
        )
        room_patch_basis = (p.plant_storage_capacity_kg_m2 -
                            cohort.state.stored_water_kg_m2) * cohort.area_fraction
        for i, (soil_p, soil_s) in enumerate(zip(soil_properties, soil_states)):
            soil_head, _ = soil_pressure_head_and_conductivity(
                soil_s.water_storage_kg_m2, soil_p
            )
            residual_store = soil_p.residual_water_content * soil_p.thickness_m * 1000.0
            available = max(0.0, soil_s.water_storage_kg_m2 - residual_store)
            request = (p.root_soil_conductance_kg_m2_s_m_per_layer[i]
                       * p.root_fraction_by_layer[i]
                       * max(0.0, soil_head - plant_head)
                       * elapsed_seconds * cohort.area_fraction)
            layer_requests[j][i] = min(request, room_patch_basis, available)

    # Enforce each cohort's finite storage room across all layers before
    # competition is resolved; otherwise independent layer requests could
    # jointly overfill one plant's storage pool.
    for j, cohort in enumerate(cohorts):
        room_patch = (cohort.properties.plant_storage_capacity_kg_m2
                      - cohort.state.stored_water_kg_m2) * cohort.area_fraction
        requested_total = sum(layer_requests[j])
        if requested_total > room_patch and requested_total > 0.0:
            scale = room_patch / requested_total
            layer_requests[j] = [value * scale for value in layer_requests[j]]

    # Layer-wise proportional allocation preserves symmetry between cohorts.
    allocations = [[0.0 for _ in soil_states] for _ in cohorts]
    layer_totals = []
    soil_after = []
    for i, (soil_p, soil_s) in enumerate(zip(soil_properties, soil_states)):
        residual_store = soil_p.residual_water_content * soil_p.thickness_m * 1000.0
        available = max(0.0, soil_s.water_storage_kg_m2 - residual_store)
        requested = sum(layer_requests[j][i] for j in range(len(cohorts)))
        allocated = min(requested, available)
        scale = 0.0 if requested == 0 else allocated / requested
        for j in range(len(cohorts)):
            allocations[j][i] = layer_requests[j][i] * scale
        layer_totals.append(allocated)
        soil_after.append(replace(
            soil_s, water_storage_kg_m2=soil_s.water_storage_kg_m2 - allocated
        ))

    exchanges = []
    cohorts_after = []
    weighted_transpiration = weighted_sw = weighted_lw = weighted_sensible = weighted_latent = 0.0
    weighted_plant_residual = 0.0
    total_air_gain = 0.0
    for j, cohort in enumerate(cohorts):
        area = cohort.area_fraction
        uptake_patch = sum(allocations[j])
        uptake_local = uptake_patch / area
        # Uptake is applied to storage before leaf supply/transpiration. Disable
        # root conductance in the local leaf calculation to prevent double draw.
        local_state = PlantState(
            cohort.state.stored_water_kg_m2 + uptake_local,
            cohort.state.leaf_temperature_k,
        )
        no_root = replace(
            cohort.properties,
            root_soil_conductance_kg_m2_s_m_per_layer=tuple(
                0.0 for _ in cohort.properties.root_fraction_by_layer
            ),
        )
        forcing = forcing_by_id[cohort.cohort_id]
        local_step = advance_plant_spac(
            properties=no_root,
            plant_state=local_state,
            soil_properties=soil_properties,
            soil_states=tuple(soil_after),
            air_state=air_state,
            air_properties=air_properties,
            elapsed_seconds=elapsed_seconds,
            absorbed_shortwave_w_m2_leaf=forcing.incoming_shortwave_w_m2_leaf,
            downwelling_longwave_w_m2=forcing.downwelling_longwave_w_m2,
            air_temperature_k=air_temperature_k,
            step_latent_heat_j_kg=step_latent_heat_j_kg,
        )
        after = PlantCohort(
            cohort.cohort_id, area, cohort.properties, local_step.plant_state_after
        )
        transp_patch = local_step.transpiration_kg_m2 * area
        exchanges.append(PlantCohortExchange(
            cohort.cohort_id, after, local_step, uptake_patch, transp_patch
        ))
        cohorts_after.append(after)
        weighted_transpiration += transp_patch
        weighted_sw += area * local_step.leaf_absorbed_shortwave_j_m2_ground
        weighted_lw += area * local_step.leaf_net_longwave_j_m2_ground
        weighted_sensible += area * local_step.leaf_sensible_heat_j_m2_ground
        weighted_latent += area * local_step.leaf_latent_heat_j_m2_ground
        weighted_plant_residual += area * (
            cohort.state.stored_water_kg_m2 + uptake_local
            - local_step.transpiration_kg_m2 - local_step.plant_state_after.stored_water_kg_m2
        )
        total_air_gain += transp_patch

    air_after = replace(
        air_state, water_vapour_kg_m2=air_state.water_vapour_kg_m2 + total_air_gain
    )
    soil_residual = (sum(s.water_storage_kg_m2 for s in soil_states)
                     - sum(s.water_storage_kg_m2 for s in soil_after) - sum(layer_totals))
    plant_residual = sum(
        c.area_fraction * c.state.stored_water_kg_m2 for c in cohorts
    ) + sum(layer_totals) - weighted_transpiration - sum(
        c.area_fraction * c.state.stored_water_kg_m2 for c in cohorts_after
    )
    return PlantCommunityStep(
        tuple(soil_after), tuple(cohorts_after), tuple(exchanges), air_state, air_after,
        tuple(layer_totals), weighted_transpiration, weighted_sw, weighted_lw,
        weighted_sensible, weighted_latent, soil_residual, plant_residual, total_air_gain,
    )
