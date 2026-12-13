"""Allocate settled airborne condensate across heterogeneous surface patches.

Prototype 38 adds a closed sensible-energy ledger to the existing Stokes
settling/capture model. Droplet temperature is an explicit input; existing
surface film is assumed to be in thermal equilibrium with its substrate.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import exp, isfinite

from nca.condensate_fate import (
    CondensateSettlingProperties, stokes_terminal_settling_velocity_m_s,
)
from nca.condensate_fate import SurfaceLiquidWaterState
from nca.surface_mosaic import SurfacePatchElement
from nca.surface_patch import SurfacePatchState
from nca.surface_energy import SurfaceThermalState
from nca.vapour_thermodynamics import AirMoistureState

WATER_SPECIFIC_HEAT_J_KG_K = 4186.0


@dataclass(frozen=True)
class PatchCondensateCapture:
    patch_id: str
    collection_efficiency: float

    def __post_init__(self) -> None:
        if not self.patch_id:
            raise ValueError("patch_id must be non-empty")
        if not isfinite(self.collection_efficiency) or not 0.0 <= self.collection_efficiency <= 1.0:
            raise ValueError("collection efficiency must be in [0, 1]")


@dataclass(frozen=True)
class PatchCondensateDeposit:
    patch_id: str
    patch_after: SurfacePatchElement
    settled_kg_m2: float
    retained_kg_m2: float
    rejected_kg_m2: float
    overflow_runoff_kg_m2: float
    total_runoff_kg_m2: float
    surface_storage_energy_change_j_m2: float
    runoff_sensible_energy_j_m2: float
    energy_balance_residual_j_m2: float


@dataclass(frozen=True)
class SurfaceMosaicCondensateStep:
    air_state_after: AirMoistureState
    patch_deposits: tuple[PatchCondensateDeposit, ...]
    settling_velocity_m_s: float
    droplet_reynolds_number: float
    settled_kg_m2: float
    area_weighted_retained_kg_m2: float
    area_weighted_runoff_kg_m2: float
    water_balance_residual_kg_m2: float
    area_weighted_droplet_sensible_heat_j_m2: float
    area_weighted_surface_storage_energy_change_j_m2: float
    area_weighted_runoff_sensible_energy_j_m2: float
    energy_balance_residual_j_m2: float


def distribute_condensate_to_patches(
    *,
    air_state: AirMoistureState,
    patches: tuple[SurfacePatchElement, ...],
    capture_properties: tuple[PatchCondensateCapture, ...],
    settling_properties: CondensateSettlingProperties,
    step_seconds: float,
    droplet_temperature_k: float,
) -> SurfaceMosaicCondensateStep:
    """Settle shared airborne liquid and allocate it to local patch stores.

    The Stokes settling fraction retains the existing well-mixed-column
    approximation. Captured droplets mix instantaneously with the substrate
    and its pre-existing film. The existing film is assumed to be at the
    substrate temperature. Capacity overflow leaves at the post-contact
    mixture temperature; uncaptured droplets leave at their incident
    temperature. No evaporation occurs in this operator.
    """
    if not patches:
        raise ValueError("at least one surface patch is required")
    if not isfinite(step_seconds) or step_seconds <= 0:
        raise ValueError("step_seconds must be finite and positive")
    if not isfinite(droplet_temperature_k) or droplet_temperature_k <= 0:
        raise ValueError("droplet temperature must be finite and above absolute zero")
    patch_ids = [patch.patch_id for patch in patches]
    capture_ids = [item.patch_id for item in capture_properties]
    if len(set(patch_ids)) != len(patch_ids) or len(set(capture_ids)) != len(capture_ids):
        raise ValueError("patch and capture IDs must be unique")
    if set(patch_ids) != set(capture_ids):
        raise ValueError("each patch must have exactly one condensate capture property")
    if abs(sum(patch.area_fraction for patch in patches) - 1.0) > 1e-9:
        raise ValueError("patch area fractions must sum to one")

    velocity, reynolds = stokes_terminal_settling_velocity_m_s(settling_properties)
    settling_fraction = 1.0 - exp(
        -velocity * step_seconds / settling_properties.column_depth_m
    )
    settled = air_state.liquid_condensate_kg_m2 * settling_fraction
    airborne_after = air_state.liquid_condensate_kg_m2 - settled
    capture_by_id = {item.patch_id: item.collection_efficiency for item in capture_properties}

    deposits: list[PatchCondensateDeposit] = []
    weighted_initial_surface = 0.0
    weighted_final_surface = 0.0
    weighted_retained = 0.0
    weighted_runoff = 0.0
    weighted_droplet_heat = 0.0
    weighted_surface_energy_change = 0.0
    weighted_runoff_energy = 0.0
    weighted_energy_residual = 0.0

    for patch in patches:
        fraction = patch.area_fraction
        efficiency = capture_by_id[patch.patch_id]
        patch.properties.validate_state(patch.state)
        initial_storage = patch.state.liquid_water.storage_kg_m2
        capacity = patch.properties.liquid_water.retention_capacity_kg_m2
        substrate_capacity = patch.properties.thermal.areal_heat_capacity_j_m2_k
        surface_temperature = patch.state.thermal.temperature_k

        captured = settled * efficiency
        rejected = settled - captured
        available = initial_storage + captured
        overflow = max(0.0, available - capacity)
        final_storage = available - overflow

        # Existing film and substrate start at the same temperature.
        # Captured droplets join this thermal pool before capacity overflow.
        existing_capacity = (
            substrate_capacity + initial_storage * WATER_SPECIFIC_HEAT_J_KG_K
        )
        incoming_capacity = captured * WATER_SPECIFIC_HEAT_J_KG_K
        total_contact_capacity = existing_capacity + incoming_capacity
        temperature_after = (
            existing_capacity * surface_temperature
            + incoming_capacity * droplet_temperature_k
        ) / total_contact_capacity

        # Heat exchanged with the pre-existing substrate + film.
        droplet_heat_to_existing_surface = (
            existing_capacity * (temperature_after - surface_temperature)
        )
        # Full stored-energy change includes the mass and sensible energy of
        # newly retained film. The overflow is separately exported below.
        surface_energy_change = (
            (substrate_capacity + final_storage * WATER_SPECIFIC_HEAT_J_KG_K)
            * temperature_after
            - (substrate_capacity + initial_storage * WATER_SPECIFIC_HEAT_J_KG_K)
            * surface_temperature
        )
        runoff = rejected + overflow
        runoff_energy = (
            rejected * WATER_SPECIFIC_HEAT_J_KG_K * droplet_temperature_k
            + overflow * WATER_SPECIFIC_HEAT_J_KG_K * temperature_after
        )
        patch_energy_residual = (
            surface_energy_change + runoff_energy
            - settled * WATER_SPECIFIC_HEAT_J_KG_K * droplet_temperature_k
        )

        updated_patch = SurfacePatchElement(
            patch_id=patch.patch_id,
            area_fraction=fraction,
            properties=patch.properties,
            state=SurfacePatchState(
                thermal=SurfaceThermalState(temperature_after),
                liquid_water=SurfaceLiquidWaterState(final_storage),
            ),
        )
        deposits.append(PatchCondensateDeposit(
            patch_id=patch.patch_id,
            patch_after=updated_patch,
            settled_kg_m2=settled,
            retained_kg_m2=captured - overflow,
            rejected_kg_m2=rejected,
            overflow_runoff_kg_m2=overflow,
            total_runoff_kg_m2=runoff,
            surface_storage_energy_change_j_m2=surface_energy_change,
            runoff_sensible_energy_j_m2=runoff_energy,
            energy_balance_residual_j_m2=patch_energy_residual,
        ))

        weighted_initial_surface += fraction * initial_storage
        weighted_final_surface += fraction * final_storage
        weighted_retained += fraction * (captured - overflow)
        weighted_runoff += fraction * runoff
        weighted_droplet_heat += fraction * droplet_heat_to_existing_surface
        weighted_surface_energy_change += fraction * surface_energy_change
        weighted_runoff_energy += fraction * runoff_energy
        weighted_energy_residual += fraction * patch_energy_residual

    air_after = AirMoistureState(
        temperature_k=air_state.temperature_k,
        water_vapour_kg_m2=air_state.water_vapour_kg_m2,
        liquid_condensate_kg_m2=airborne_after,
    )
    water_residual = (
        air_state.liquid_condensate_kg_m2 + weighted_initial_surface
        - air_after.liquid_condensate_kg_m2
        - weighted_final_surface - weighted_runoff
    )
    # The airborne droplets retain their explicit incident temperature during
    # this settling-only operator; only settled mass crosses the surface boundary.
    energy_residual = (
        weighted_surface_energy_change + weighted_runoff_energy
        - settled * WATER_SPECIFIC_HEAT_J_KG_K * droplet_temperature_k
    )
    return SurfaceMosaicCondensateStep(
        air_state_after=air_after,
        patch_deposits=tuple(deposits),
        settling_velocity_m_s=velocity,
        droplet_reynolds_number=reynolds,
        settled_kg_m2=settled,
        area_weighted_retained_kg_m2=weighted_retained,
        area_weighted_runoff_kg_m2=weighted_runoff,
        water_balance_residual_kg_m2=water_residual,
        area_weighted_droplet_sensible_heat_j_m2=weighted_droplet_heat,
        area_weighted_surface_storage_energy_change_j_m2=weighted_surface_energy_change,
        area_weighted_runoff_sensible_energy_j_m2=weighted_runoff_energy,
        energy_balance_residual_j_m2=energy_residual,
    )
