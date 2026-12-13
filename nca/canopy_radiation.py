"""Layered canopy shortwave attenuation and energy partition.

This is a one-dimensional, top-to-bottom Beer-Lambert canopy approximation.
Direct and diffuse radiation use separate explicit extinction coefficients.
At each canopy layer, intercepted energy is partitioned into leaf absorption,
downward redistribution, and upward loss. The ledger closes exactly.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import exp, isfinite


@dataclass(frozen=True)
class CanopyOpticalLayer:
    layer_id: str
    leaf_area_index: float
    direct_extinction_coefficient: float
    diffuse_extinction_coefficient: float
    leaf_shortwave_absorptance: float
    nonabsorbed_downward_fraction: float

    def __post_init__(self) -> None:
        values = (
            self.leaf_area_index,
            self.direct_extinction_coefficient,
            self.diffuse_extinction_coefficient,
            self.leaf_shortwave_absorptance,
            self.nonabsorbed_downward_fraction,
        )
        if not self.layer_id or not all(isfinite(v) for v in values):
            raise ValueError("canopy layer ID and optical parameters must be finite")
        if self.leaf_area_index < 0:
            raise ValueError("leaf area index cannot be negative")
        if min(self.direct_extinction_coefficient, self.diffuse_extinction_coefficient) < 0:
            raise ValueError("extinction coefficients cannot be negative")
        if not 0 <= self.leaf_shortwave_absorptance <= 1:
            raise ValueError("leaf absorptance must be in [0, 1]")
        if not 0 <= self.nonabsorbed_downward_fraction <= 1:
            raise ValueError("downward redistribution fraction must be in [0, 1]")


@dataclass(frozen=True)
class CanopyLayerRadiation:
    layer_id: str
    direct_incident_w_m2: float
    diffuse_incident_w_m2: float
    direct_intercepted_w_m2: float
    diffuse_intercepted_w_m2: float
    direct_absorbed_w_m2_ground: float
    diffuse_absorbed_w_m2_ground: float
    direct_downward_w_m2: float
    diffuse_downward_w_m2: float
    direct_upward_loss_w_m2: float
    diffuse_upward_loss_w_m2: float

    @property
    def total_absorbed_w_m2_ground(self) -> float:
        return self.direct_absorbed_w_m2_ground + self.diffuse_absorbed_w_m2_ground


@dataclass(frozen=True)
class CanopyRadiationStep:
    layer_exchanges: tuple[CanopyLayerRadiation, ...]
    incoming_direct_w_m2: float
    incoming_diffuse_w_m2: float
    bottom_direct_w_m2: float
    bottom_diffuse_w_m2: float
    total_leaf_absorption_w_m2_ground: float
    total_upward_loss_w_m2: float
    direct_energy_residual_w_m2: float
    diffuse_energy_residual_w_m2: float


def advance_canopy_shortwave(
    *,
    layers_top_to_bottom: tuple[CanopyOpticalLayer, ...],
    direct_shortwave_w_m2: float,
    diffuse_shortwave_w_m2: float,
) -> CanopyRadiationStep:
    """Propagate shortwave through ordered canopy layers.

    Extinction coefficients are effective Beer-Lambert coefficients per unit
    LAI. The nonabsorbed intercepted portion is divided between downward
    redistribution and upward loss using the explicit fraction. Multiple
    scattering between layers, angular ray tracing and spectral dependence
    are outside this approximation.
    """
    if not layers_top_to_bottom:
        raise ValueError("at least one canopy layer is required")
    if not all(isfinite(v) and v >= 0 for v in (
        direct_shortwave_w_m2, diffuse_shortwave_w_m2
    )):
        raise ValueError("incoming shortwave fluxes must be finite and non-negative")
    ids = [layer.layer_id for layer in layers_top_to_bottom]
    if len(set(ids)) != len(ids):
        raise ValueError("canopy layer IDs must be unique")

    direct = direct_shortwave_w_m2
    diffuse = diffuse_shortwave_w_m2
    exchanges = []
    total_absorbed = total_upward = 0.0
    for layer in layers_top_to_bottom:
        direct_incident, diffuse_incident = direct, diffuse
        direct_transmission = exp(
            -layer.direct_extinction_coefficient * layer.leaf_area_index
        )
        diffuse_transmission = exp(
            -layer.diffuse_extinction_coefficient * layer.leaf_area_index
        )
        direct_intercepted = direct_incident * (1.0 - direct_transmission)
        diffuse_intercepted = diffuse_incident * (1.0 - diffuse_transmission)
        direct_absorbed = direct_intercepted * layer.leaf_shortwave_absorptance
        diffuse_absorbed = diffuse_intercepted * layer.leaf_shortwave_absorptance
        direct_nonabsorbed = direct_intercepted - direct_absorbed
        diffuse_nonabsorbed = diffuse_intercepted - diffuse_absorbed
        direct_down = direct_incident * direct_transmission + (
            direct_nonabsorbed * layer.nonabsorbed_downward_fraction
        )
        diffuse_down = diffuse_incident * diffuse_transmission + (
            diffuse_nonabsorbed * layer.nonabsorbed_downward_fraction
        )
        direct_up = direct_nonabsorbed * (1.0 - layer.nonabsorbed_downward_fraction)
        diffuse_up = diffuse_nonabsorbed * (1.0 - layer.nonabsorbed_downward_fraction)
        exchanges.append(CanopyLayerRadiation(
            layer.layer_id, direct_incident, diffuse_incident,
            direct_intercepted, diffuse_intercepted,
            direct_absorbed, diffuse_absorbed,
            direct_down, diffuse_down, direct_up, diffuse_up,
        ))
        direct, diffuse = direct_down, diffuse_down
        total_absorbed += direct_absorbed + diffuse_absorbed
        total_upward += direct_up + diffuse_up

    direct_residual = direct_shortwave_w_m2 - direct - sum(
        e.direct_absorbed_w_m2_ground + e.direct_upward_loss_w_m2
        for e in exchanges
    )
    diffuse_residual = diffuse_shortwave_w_m2 - diffuse - sum(
        e.diffuse_absorbed_w_m2_ground + e.diffuse_upward_loss_w_m2
        for e in exchanges
    )
    return CanopyRadiationStep(
        tuple(exchanges), direct_shortwave_w_m2, diffuse_shortwave_w_m2,
        direct, diffuse, total_absorbed, total_upward,
        direct_residual, diffuse_residual,
    )
