"""Allocate settled airborne condensate across heterogeneous surface patches.

The air column is horizontally well mixed, so the same settling mass per unit
patch area reaches each patch. Patch-specific collection efficiency and
retention capacity determine retained liquid versus immediate runoff.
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

WATER_SPECIFIC_HEAT_J_KG_K = 4186.0
from nca.vapour_thermodynamics import AirMoistureState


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


def distribute_condensate_to_patches(
    *,
    air_state: AirMoistureState,
    patches: tuple[SurfacePatchElement, ...],
    capture_properties: tuple[PatchCondensateCapture, ...],
    settling_properties: CondensateSettlingProperties,
    step_seconds: float,
    droplet_temperature_k: float,
) -> SurfaceMosaicCondensateStep:
    """Settle shared airborne liquid and allocate it to local patch stores."""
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
    for patch in patches:
        fraction = patch.area_fraction
        efficiency = capture_by_id[patch.patch_id]
        initial = patch.state.liquid_water.storage_kg_m2
        capacity = patch.properties.liquid_water.retention_capacity_kg_m2
        patch.properties.validate_state(patch.state)
        retained_input = settled * efficiency
        rejected = settled - retained_input
        available = initial + retained_input
        overflow = max(0.0, available - capacity)
        final_storage = available - overflow
        runoff = rejected + overflow
        # Captured droplets exchange sensible heat with the surface layer.
        # A perfectly mixed, instantaneous contact is assumed for this step.
        surface_heat_capacity = patch.properties.thermal.areal_heat_capacity_j_m2_k
        droplet_heat_capacity = retained_input * WATER_SPECIFIC_HEAT_J_KG_K
        surface_temperature = patch.state.thermal.temperature_k
        temperature_after_contact = (
            surface_heat_capacity * surface_temperature
            + droplet_heat_capacity * droplet_temperature_k
        ) / (surface_heat_capacity + droplet_heat_capacity)
        droplet_heat_to_surface = (
            droplet_heat_capacity * WATER_SPECIFIC_HEAT_J_KG_K / WATER_SPECIFIC_HEAT_J_KG_K
            * (droplet_temperature_k - temperature_after_contact)
        )
        updated_patch = SurfacePatchElement(
            patch_id=patch.patch_id,
            area_fraction=fraction,
            properties=patch.properties,
            state=SurfacePatchState(
                thermal=type(patch.state.thermal)(temperature_after_contact),
                liquid_water=SurfaceLiquidWaterState(final_storage),
            ),
        )
        deposits.append(PatchCondensateDeposit(
            patch_id=patch.patch_id,
            patch_after=updated_patch,
            settled_kg_m2=settled,
            retained_kg_m2=retained_input - overflow,
            rejected_kg_m2=rejected,
            overflow_runoff_kg_m2=overflow,
            total_runoff_kg_m2=runoff,
        ))
        weighted_initial_surface += fraction * initial
        weighted_final_surface += fraction * final_storage
        weighted_retained += fraction * (retained_input - overflow)
        weighted_runoff += fraction * runoff
        weighted_droplet_heat += fraction * droplet_heat_to_surface

    air_after = AirMoistureState(
        temperature_k=air_state.temperature_k,
        water_vapour_kg_m2=air_state.water_vapour_kg_m2,
        liquid_condensate_kg_m2=airborne_after,
    )
    residual = (
        air_state.liquid_condensate_kg_m2 + weighted_initial_surface
        - air_after.liquid_condensate_kg_m2
        - weighted_final_surface - weighted_runoff
    )
    return SurfaceMosaicCondensateStep(
        air_state_after=air_after,
        patch_deposits=tuple(deposits),
        settling_velocity_m_s=velocity,
        droplet_reynolds_number=reynolds,
        settled_kg_m2=settled,
        area_weighted_retained_kg_m2=weighted_retained,
        area_weighted_runoff_kg_m2=weighted_runoff,
        water_balance_residual_kg_m2=residual,
        area_weighted_droplet_sensible_heat_j_m2=weighted_droplet_heat,
    )
