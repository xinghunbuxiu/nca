"""Area-weighted energy exchange for heterogeneous local surface patches.

Each patch retains its own temperature and physical properties. The mosaic
aggregates fluxes by area fraction; it never averages nonlinear material
properties or patch temperatures into a fictitious homogeneous surface.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isclose, isfinite

from nca.surface_energy import (
    SurfaceEnergyForcing, SurfaceEnergyStep, SurfaceThermalState, advance_surface_temperature,
)
from nca.surface_patch import SurfacePatchProperties, SurfacePatchState


@dataclass(frozen=True)
class SurfacePatchElement:
    patch_id: str
    area_fraction: float
    properties: SurfacePatchProperties
    state: SurfacePatchState

    def __post_init__(self) -> None:
        if not self.patch_id:
            raise ValueError("patch_id must be non-empty")
        if not isfinite(self.area_fraction) or self.area_fraction <= 0:
            raise ValueError("area_fraction must be finite and positive")
        self.properties.validate_state(self.state)


@dataclass(frozen=True)
class SurfacePatchForcing:
    patch_id: str
    forcing: SurfaceEnergyForcing

    def __post_init__(self) -> None:
        if not self.patch_id:
            raise ValueError("patch_id must be non-empty")


@dataclass(frozen=True)
class SurfaceMosaicStep:
    patches_after: tuple[SurfacePatchElement, ...]
    patch_energy_steps: tuple[tuple[str, SurfaceEnergyStep], ...]
    area_weighted_absorbed_shortwave_w_m2: float
    area_weighted_absorbed_longwave_w_m2: float
    area_weighted_emitted_longwave_w_m2: float
    area_weighted_sensible_heat_flux_w_m2: float
    area_weighted_latent_heat_flux_w_m2: float
    area_weighted_ground_heat_flux_w_m2: float
    area_weighted_net_energy_flux_w_m2: float


def advance_surface_mosaic(
    patches: tuple[SurfacePatchElement, ...],
    forcings: tuple[SurfacePatchForcing, ...],
    elapsed_seconds: float,
) -> SurfaceMosaicStep:
    """Advance distinct patches and aggregate their energy fluxes by area.

    Patch IDs are local spatial keys, not material categories. Each patch
    receives its own forcing and keeps its own thermal and liquid-water state.
    The forcing may be shared by multiple patches or vary spatially.
    """
    if not patches:
        raise ValueError("at least one surface patch is required")
    if not isfinite(elapsed_seconds) or elapsed_seconds <= 0:
        raise ValueError("elapsed_seconds must be finite and positive")

    patch_ids = [patch.patch_id for patch in patches]
    forcing_ids = [forcing.patch_id for forcing in forcings]
    if len(set(patch_ids)) != len(patch_ids):
        raise ValueError("surface patch IDs must be unique")
    if len(set(forcing_ids)) != len(forcing_ids):
        raise ValueError("surface forcing IDs must be unique")
    if set(patch_ids) != set(forcing_ids):
        raise ValueError("each surface patch must have exactly one forcing")

    total_fraction = sum(patch.area_fraction for patch in patches)
    if not isclose(total_fraction, 1.0, rel_tol=0.0, abs_tol=1e-9):
        raise ValueError("surface patch area fractions must sum to one")

    forcing_by_id = {item.patch_id: item.forcing for item in forcings}
    updated: list[SurfacePatchElement] = []
    steps: list[tuple[str, SurfaceEnergyStep]] = []
    aggregate_names = (
        "absorbed_shortwave_w_m2",
        "absorbed_longwave_w_m2",
        "emitted_longwave_w_m2",
        "sensible_heat_flux_w_m2",
        "latent_heat_flux_w_m2",
        "ground_heat_flux_w_m2",
        "net_energy_flux_w_m2",
    )
    totals = {name: 0.0 for name in aggregate_names}

    for patch in patches:
        step = advance_surface_temperature(
            patch.state.thermal,
            patch.properties.thermal,
            forcing_by_id[patch.patch_id],
            elapsed_seconds,
        )
        updated_state = SurfacePatchState(
            thermal=SurfaceThermalState(step.temperature_after_k),
            liquid_water=patch.state.liquid_water,
        )
        updated.append(SurfacePatchElement(
            patch_id=patch.patch_id,
            area_fraction=patch.area_fraction,
            properties=patch.properties,
            state=updated_state,
        ))
        steps.append((patch.patch_id, step))
        for name in aggregate_names:
            totals[name] += patch.area_fraction * getattr(step, name)

    return SurfaceMosaicStep(
        patches_after=tuple(updated),
        patch_energy_steps=tuple(steps),
        area_weighted_absorbed_shortwave_w_m2=totals["absorbed_shortwave_w_m2"],
        area_weighted_absorbed_longwave_w_m2=totals["absorbed_longwave_w_m2"],
        area_weighted_emitted_longwave_w_m2=totals["emitted_longwave_w_m2"],
        area_weighted_sensible_heat_flux_w_m2=totals["sensible_heat_flux_w_m2"],
        area_weighted_latent_heat_flux_w_m2=totals["latent_heat_flux_w_m2"],
        area_weighted_ground_heat_flux_w_m2=totals["ground_heat_flux_w_m2"],
        area_weighted_net_energy_flux_w_m2=totals["net_energy_flux_w_m2"],
    )
