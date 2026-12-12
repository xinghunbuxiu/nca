"""Lumped surface energy balance with explicit SI-unit fluxes.

This is a local grey-surface model. Atmospheric, cloud, latent-heat and
subsurface fluxes are supplied by their own world processes; this module does
not invent them. Positive outgoing fluxes cool the surface.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

STEFAN_BOLTZMANN_W_M2_K4 = 5.670374419e-8


def _finite(name: str, value: float) -> None:
    if not isfinite(value):
        raise ValueError(f"{name} must be finite")


@dataclass(frozen=True)
class SurfaceThermalProperties:
    """Broadband properties of one surface layer."""

    albedo: float
    emissivity: float
    areal_heat_capacity_j_m2_k: float
    sensible_heat_transfer_w_m2_k: float

    def __post_init__(self) -> None:
        values = (
            self.albedo, self.emissivity,
            self.areal_heat_capacity_j_m2_k,
            self.sensible_heat_transfer_w_m2_k,
        )
        if not all(isfinite(value) for value in values):
            raise ValueError("surface properties must be finite")
        if not 0.0 <= self.albedo <= 1.0:
            raise ValueError("albedo must be in [0, 1]")
        if not 0.0 <= self.emissivity <= 1.0:
            raise ValueError("emissivity must be in [0, 1]")
        if self.areal_heat_capacity_j_m2_k <= 0:
            raise ValueError("areal heat capacity must be positive")
        if self.sensible_heat_transfer_w_m2_k < 0:
            raise ValueError("sensible heat transfer coefficient cannot be negative")


@dataclass(frozen=True)
class SurfaceThermalState:
    temperature_k: float

    def __post_init__(self) -> None:
        if not isfinite(self.temperature_k) or self.temperature_k <= 0:
            raise ValueError("temperature_k must be finite and above absolute zero")


@dataclass(frozen=True)
class SurfaceEnergyForcing:
    """Fluxes supplied by radiation, atmosphere, hydrology and subsurface."""

    direct_shortwave_w_m2: float
    diffuse_shortwave_w_m2: float
    downwelling_longwave_w_m2: float
    air_temperature_k: float
    latent_heat_flux_w_m2: float = 0.0
    ground_heat_flux_w_m2: float = 0.0

    def __post_init__(self) -> None:
        for name in (
            "direct_shortwave_w_m2", "diffuse_shortwave_w_m2",
            "downwelling_longwave_w_m2", "air_temperature_k",
            "latent_heat_flux_w_m2", "ground_heat_flux_w_m2",
        ):
            _finite(name, getattr(self, name))
        if min(
            self.direct_shortwave_w_m2,
            self.diffuse_shortwave_w_m2,
            self.downwelling_longwave_w_m2,
        ) < 0:
            raise ValueError("incoming radiation fluxes cannot be negative")
        if self.air_temperature_k <= 0:
            raise ValueError("air_temperature_k must be above absolute zero")


@dataclass(frozen=True)
class SurfaceEnergyStep:
    temperature_before_k: float
    temperature_after_k: float
    absorbed_shortwave_w_m2: float
    absorbed_longwave_w_m2: float
    emitted_longwave_w_m2: float
    sensible_heat_flux_w_m2: float
    latent_heat_flux_w_m2: float
    ground_heat_flux_w_m2: float
    net_energy_flux_w_m2: float


def advance_surface_temperature(
    state: SurfaceThermalState,
    properties: SurfaceThermalProperties,
    forcing: SurfaceEnergyForcing,
    elapsed_seconds: float,
) -> SurfaceEnergyStep:
    """Advance a surface layer by explicit Euler integration.

    Positive latent and ground heat fluxes are defined as energy leaving the
    surface layer. Negative values represent condensation or heat entering
    from below. The caller must choose a stable time step for its conditions.
    """
    if not isfinite(elapsed_seconds) or elapsed_seconds <= 0:
        raise ValueError("elapsed_seconds must be finite and positive")

    absorbed_shortwave = (
        (1.0 - properties.albedo)
        * (forcing.direct_shortwave_w_m2 + forcing.diffuse_shortwave_w_m2)
    )
    absorbed_longwave = (
        properties.emissivity * forcing.downwelling_longwave_w_m2
    )
    emitted_longwave = (
        properties.emissivity
        * STEFAN_BOLTZMANN_W_M2_K4
        * state.temperature_k ** 4
    )
    sensible = (
        properties.sensible_heat_transfer_w_m2_k
        * (state.temperature_k - forcing.air_temperature_k)
    )
    net_flux = (
        absorbed_shortwave + absorbed_longwave - emitted_longwave
        - sensible - forcing.latent_heat_flux_w_m2
        - forcing.ground_heat_flux_w_m2
    )
    new_temperature = (
        state.temperature_k
        + net_flux * elapsed_seconds
        / properties.areal_heat_capacity_j_m2_k
    )
    if not isfinite(new_temperature) or new_temperature <= 0:
        raise ValueError(
            "time step is unstable for these fluxes; reduce elapsed_seconds"
        )

    return SurfaceEnergyStep(
        temperature_before_k=state.temperature_k,
        temperature_after_k=new_temperature,
        absorbed_shortwave_w_m2=absorbed_shortwave,
        absorbed_longwave_w_m2=absorbed_longwave,
        emitted_longwave_w_m2=emitted_longwave,
        sensible_heat_flux_w_m2=sensible,
        latent_heat_flux_w_m2=forcing.latent_heat_flux_w_m2,
        ground_heat_flux_w_m2=forcing.ground_heat_flux_w_m2,
        net_energy_flux_w_m2=net_flux,
    )
