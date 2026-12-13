"""Minimal root-zone, plant-storage and leaf energy/water exchange.

All conductances and leaf properties are explicit inputs. This is a hydraulic
and leaf-surface energy model, not a complete plant physiology model.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from math import isfinite

from nca.layered_soil import (
    SoilLayerProperties, SoilLayerState, soil_pressure_head_and_conductivity,
)
from nca.local_air import AirColumnProperties
from nca.vapour_thermodynamics import (
    AirMoistureState, saturation_vapour_pressure_pa,
)

STEFAN_BOLTZMANN_W_M2_K4 = 5.670374419e-8
WATER_VAPOUR_GAS_CONSTANT_J_KG_K = 461.5


@dataclass(frozen=True)
class PlantHydraulicProperties:
    root_fraction_by_layer: tuple[float, ...]
    root_soil_conductance_kg_m2_s_m_per_layer: tuple[float, ...]
    plant_storage_capacity_kg_m2: float
    plant_water_potential_dry_m: float
    plant_water_potential_full_m: float
    stem_leaf_conductance_kg_m2_s_m: float
    leaf_area_index: float
    leaf_vapour_conductance_kg_m2_leaf_s_pa: float
    leaf_heat_capacity_j_m2_leaf_k: float
    leaf_longwave_emissivity: float
    leaf_shortwave_absorptance: float
    leaf_sensible_heat_transfer_w_m2_leaf_k: float

    def __post_init__(self):
        n = len(self.root_fraction_by_layer)
        if n == 0 or len(self.root_soil_conductance_kg_m2_s_m_per_layer) != n:
            raise ValueError("root fractions and conductances must have matching non-empty layers")
        vals = (self.plant_storage_capacity_kg_m2, self.plant_water_potential_dry_m,
                self.plant_water_potential_full_m, self.stem_leaf_conductance_kg_m2_s_m,
                self.leaf_area_index, self.leaf_vapour_conductance_kg_m2_leaf_s_pa,
                self.leaf_heat_capacity_j_m2_leaf_k, self.leaf_longwave_emissivity,
                self.leaf_shortwave_absorptance, self.leaf_sensible_heat_transfer_w_m2_leaf_k,
                *self.root_fraction_by_layer, *self.root_soil_conductance_kg_m2_s_m_per_layer)
        if not all(isfinite(v) for v in vals):
            raise ValueError("plant parameters must be finite")
        if abs(sum(self.root_fraction_by_layer) - 1.0) > 1e-9 or min(self.root_fraction_by_layer) < 0:
            raise ValueError("root fractions must be non-negative and sum to one")
        if min(self.root_soil_conductance_kg_m2_s_m_per_layer) < 0:
            raise ValueError("root conductances cannot be negative")
        if self.plant_storage_capacity_kg_m2 <= 0 or self.stem_leaf_conductance_kg_m2_s_m <= 0:
            raise ValueError("plant capacity and stem/leaf conductance must be positive")
        if self.plant_water_potential_dry_m >= self.plant_water_potential_full_m:
            raise ValueError("dry plant water potential must be more negative than full potential")
        if self.leaf_area_index <= 0 or self.leaf_heat_capacity_j_m2_leaf_k <= 0:
            raise ValueError("leaf area index and heat capacity must be positive")
        if self.leaf_vapour_conductance_kg_m2_leaf_s_pa < 0 or self.leaf_sensible_heat_transfer_w_m2_leaf_k < 0:
            raise ValueError("leaf transfer conductances cannot be negative")
        if not 0 <= self.leaf_longwave_emissivity <= 1 or not 0 <= self.leaf_shortwave_absorptance <= 1:
            raise ValueError("leaf radiative properties must be in [0, 1]")


@dataclass(frozen=True)
class PlantState:
    stored_water_kg_m2: float
    leaf_temperature_k: float

    def __post_init__(self):
        if not isfinite(self.stored_water_kg_m2) or self.stored_water_kg_m2 < 0:
            raise ValueError("plant water storage must be finite and non-negative")
        if not isfinite(self.leaf_temperature_k) or self.leaf_temperature_k <= 0:
            raise ValueError("leaf temperature must be finite and positive")


@dataclass(frozen=True)
class PlantStep:
    soil_states_after: tuple[SoilLayerState, ...]
    plant_state_after: PlantState
    air_state_after: AirMoistureState
    root_uptake_by_layer_kg_m2: tuple[float, ...]
    root_zone_uptake_kg_m2: float
    stem_to_leaf_supply_kg_m2: float
    transpiration_kg_m2: float
    leaf_absorbed_shortwave_j_m2_ground: float
    leaf_net_longwave_j_m2_ground: float
    leaf_sensible_heat_j_m2_ground: float
    leaf_latent_heat_j_m2_ground: float
    leaf_energy_residual_j_m2_ground: float
    plant_water_residual_kg_m2: float
    soil_water_residual_kg_m2: float
    air_water_gain_kg_m2: float


def advance_plant_spac(
    *,
    properties: PlantHydraulicProperties,
    plant_state: PlantState,
    soil_properties: tuple[SoilLayerProperties, ...],
    soil_states: tuple[SoilLayerState, ...],
    air_state: AirMoistureState,
    air_properties: AirColumnProperties,
    elapsed_seconds: float,
    absorbed_shortwave_w_m2_leaf: float,
    downwelling_longwave_w_m2: float,
    air_temperature_k: float,
    step_latent_heat_j_kg: float,
) -> PlantStep:
    """Advance one plant over one ground-area control volume.

    Root uptake is driven by soil-to-plant water-potential gradients. A single
    plant storage pool mediates root uptake and transpiration; leaf energy is
    solved with actual (storage-limited) transpiration.
    """
    if len(soil_properties) != len(soil_states) or len(soil_states) != len(properties.root_fraction_by_layer):
        raise ValueError("soil layers, states and root distributions must match")
    scalars = (elapsed_seconds, absorbed_shortwave_w_m2_leaf, downwelling_longwave_w_m2,
               air_temperature_k, step_latent_heat_j_kg)
    if not all(isfinite(v) for v in scalars) or elapsed_seconds <= 0:
        raise ValueError("forcing values must be finite and timestep positive")
    if min(absorbed_shortwave_w_m2_leaf, downwelling_longwave_w_m2) < 0 or step_latent_heat_j_kg <= 0:
        raise ValueError("radiation must be non-negative and latent heat positive")
    if not 0 <= plant_state.stored_water_kg_m2 <= properties.plant_storage_capacity_kg_m2:
        raise ValueError("plant water storage exceeds configured capacity")
    if air_temperature_k != air_state.temperature_k:
        raise ValueError("air temperature must match the moisture state")
    if not 273.15 <= plant_state.leaf_temperature_k <= 323.15:
        raise ValueError("leaf temperature must be within the liquid-water saturation model range")

    storage_fraction = plant_state.stored_water_kg_m2 / properties.plant_storage_capacity_kg_m2
    plant_head = (properties.plant_water_potential_dry_m
                  + storage_fraction * (properties.plant_water_potential_full_m
                                        - properties.plant_water_potential_dry_m))
    uptake = []
    soil_after_uptake = []
    remaining_capacity = properties.plant_storage_capacity_kg_m2 - plant_state.stored_water_kg_m2
    for i, (sp, ss) in enumerate(zip(soil_properties, soil_states)):
        soil_head, _ = soil_pressure_head_and_conductivity(ss.water_storage_kg_m2, sp)
        available = max(0.0, ss.water_storage_kg_m2 -
                        sp.residual_water_content * sp.thickness_m * 1000.0)
        offer = (properties.root_soil_conductance_kg_m2_s_m_per_layer[i]
                 * max(0.0, soil_head - plant_head) * elapsed_seconds
                 * properties.root_fraction_by_layer[i])
        taken = min(available, offer, remaining_capacity)
        uptake.append(taken)
        remaining_capacity -= taken
        soil_after_uptake.append(replace(ss, water_storage_kg_m2=ss.water_storage_kg_m2 - taken))

    root_total = sum(uptake)
    plant_available = plant_state.stored_water_kg_m2 + root_total
    post_uptake_fraction = plant_available / properties.plant_storage_capacity_kg_m2
    post_uptake_head = (properties.plant_water_potential_dry_m
                        + post_uptake_fraction * (properties.plant_water_potential_full_m
                                                  - properties.plant_water_potential_dry_m))
    # Stem/leaf pathway conductance is in kg m-2 s-1 per metre of water head.
    # The leaf water potential is represented by the same storage-dependent
    # plant potential in this minimal single-pool model.
    leaf_vp = saturation_vapour_pressure_pa(plant_state.leaf_temperature_k)
    air_vp = (air_state.water_vapour_kg_m2 * WATER_VAPOUR_GAS_CONSTANT_J_KG_K
              * air_state.temperature_k / air_properties.depth_m)
    vapour_demand = (properties.leaf_vapour_conductance_kg_m2_leaf_s_pa
                     * max(0.0, leaf_vp - air_vp)
                     * properties.leaf_area_index * elapsed_seconds)
    stem_supply = min(
        plant_available,
        properties.stem_leaf_conductance_kg_m2_s_m
        * max(0.0, post_uptake_head - properties.plant_water_potential_dry_m)
        * elapsed_seconds,
    )
    transpiration = min(vapour_demand, stem_supply, plant_available)
    plant_after = plant_available - transpiration
    air_after = replace(
        air_state,
        water_vapour_kg_m2=air_state.water_vapour_kg_m2 + transpiration,
    )

    lai = properties.leaf_area_index
    absorbed_sw = (absorbed_shortwave_w_m2_leaf * properties.leaf_shortwave_absorptance\n                   * lai * elapsed_seconds)
    emitted_lw_flux = (properties.leaf_longwave_emissivity * STEFAN_BOLTZMANN_W_M2_K4
                       * plant_state.leaf_temperature_k ** 4)
    absorbed_lw_flux = properties.leaf_longwave_emissivity * downwelling_longwave_w_m2
    net_lw = (absorbed_lw_flux - emitted_lw_flux) * lai * elapsed_seconds
    sensible_flux = (properties.leaf_sensible_heat_transfer_w_m2_leaf_k
                     * (plant_state.leaf_temperature_k - air_temperature_k))
    sensible = sensible_flux * lai * elapsed_seconds
    latent = transpiration * step_latent_heat_j_kg
    net_energy = absorbed_sw + net_lw - sensible - latent
    leaf_capacity_ground = properties.leaf_heat_capacity_j_m2_leaf_k * lai
    leaf_temp_after = plant_state.leaf_temperature_k + net_energy / leaf_capacity_ground
    if not 273.15 <= leaf_temp_after <= 323.15:
        raise ValueError("leaf energy step left the liquid-water saturation model range")
    # Report closure against the explicit lumped leaf heat store.
    stored_leaf_energy = leaf_capacity_ground * (leaf_temp_after - plant_state.leaf_temperature_k)
    energy_residual = net_energy - stored_leaf_energy
    final_plant = PlantState(plant_after, leaf_temp_after)
    soil_residual = (sum(s.water_storage_kg_m2 for s in soil_states) -
                     sum(s.water_storage_kg_m2 for s in soil_after_uptake) - root_total)
    plant_residual = (plant_state.stored_water_kg_m2 + root_total -
                      transpiration - final_plant.stored_water_kg_m2)
    return PlantStep(
        tuple(soil_after_uptake), final_plant, air_after, tuple(uptake), root_total,
        stem_supply, transpiration, absorbed_sw, net_lw, sensible, latent,
        energy_residual, plant_residual, soil_residual, transpiration,
    )
