"""Shortwave transfer through a simplified plane-parallel atmosphere.

The model separates direct-beam extinction from the downward diffuse share
of scattered energy. It is a broadband, single-scattering approximation.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import exp, isfinite, sin


@dataclass(frozen=True)
class ShortwaveAtmosphere:
    """Dimensionless broadband column parameters."""

    vertical_optical_depth: float
    single_scattering_albedo: float
    downward_scatter_fraction: float

    def __post_init__(self) -> None:
        values = (
            self.vertical_optical_depth,
            self.single_scattering_albedo,
            self.downward_scatter_fraction,
        )
        if not all(isfinite(value) for value in values):
            raise ValueError("atmospheric parameters must be finite")
        if self.vertical_optical_depth < 0:
            raise ValueError("optical depth cannot be negative")
        if not 0.0 <= self.single_scattering_albedo <= 1.0:
            raise ValueError("single_scattering_albedo must be in [0, 1]")
        if not 0.0 <= self.downward_scatter_fraction <= 1.0:
            raise ValueError("downward_scatter_fraction must be in [0, 1]")


@dataclass(frozen=True)
class SurfaceShortwave:
    direct_normal_w_m2: float
    direct_horizontal_w_m2: float
    diffuse_horizontal_w_m2: float
    atmospheric_absorption_w_m2: float
    upward_scattered_w_m2: float


def transmit_shortwave(
    top_of_atmosphere_direct_normal_w_m2: float,
    solar_altitude_rad: float,
    atmosphere: ShortwaveAtmosphere,
) -> SurfaceShortwave:
    """Calculate broadband direct and diffuse shortwave at a horizontal surface.

    Beer-Lambert extinction uses optical air mass approximated as 1/sin(h).
    The extinguished beam is partitioned into absorption, downward diffuse
    radiation and upward-scattered radiation. Multiple scattering, clouds, spectral effects,
    refraction and terrain horizons are intentionally outside this prototype.
    """
    if not isfinite(top_of_atmosphere_direct_normal_w_m2):
        raise ValueError("top-of-atmosphere irradiance must be finite")
    if top_of_atmosphere_direct_normal_w_m2 < 0:
        raise ValueError("top-of-atmosphere irradiance cannot be negative")
    if not isfinite(solar_altitude_rad):
        raise ValueError("solar altitude must be finite")

    if solar_altitude_rad <= 0.0 or top_of_atmosphere_direct_normal_w_m2 == 0.0:
        return SurfaceShortwave(0.0, 0.0, 0.0, 0.0, 0.0)

    sine_altitude = sin(solar_altitude_rad)
    if sine_altitude <= 0.0:
        return SurfaceShortwave(0.0, 0.0, 0.0, 0.0, 0.0)

    top_horizontal = top_of_atmosphere_direct_normal_w_m2 * sine_altitude
    transmittance = exp(
        -atmosphere.vertical_optical_depth / sine_altitude
    )
    direct_normal = top_of_atmosphere_direct_normal_w_m2 * transmittance
    direct_horizontal = direct_normal * sine_altitude
    extinguished = max(0.0, top_horizontal - direct_horizontal)
    scattered = extinguished * atmosphere.single_scattering_albedo
    diffuse = scattered * atmosphere.downward_scatter_fraction
    upward_scattered = scattered - diffuse
    absorbed = extinguished * (1.0 - atmosphere.single_scattering_albedo)

    return SurfaceShortwave(
        direct_normal_w_m2=direct_normal,
        direct_horizontal_w_m2=direct_horizontal,
        diffuse_horizontal_w_m2=diffuse,
        atmospheric_absorption_w_m2=absorbed,
        upward_scattered_w_m2=upward_scattered,
    )
