"""Two-body orbital and geometric solar-illumination calculations.

All inputs use SI units or radians. This module describes environmental
physics only; it does not expose hidden world properties to an individual.
Atmospheric scattering, clouds, terrain shadows and multiple stars are not
modelled in this first deterministic baseline.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import asin, atan2, cos, pi, sin, sqrt


@dataclass(frozen=True)
class Star:
    """Radiating star represented by bolometric luminosity in watts."""

    luminosity_w: float

    def __post_init__(self) -> None:
        if self.luminosity_w <= 0:
            raise ValueError("luminosity_w must be positive")


@dataclass(frozen=True)
class PlanetOrbit:
    """Planet configuration for a fixed Keplerian two-body orbit.

    orbital_phase_at_epoch_rad is mean anomaly at the simulation epoch.
    seasonal_phase_offset_rad maps true anomaly to the planet's seasonal
    longitude, where zero is the chosen vernal-equinox reference.
    rotation_period_s is signed: negative values represent retrograde spin.
    rotation_phase_at_epoch_rad is the local sidereal angle at epoch.
    """

    semi_major_axis_m: float
    eccentricity: float
    orbital_period_s: float
    axial_tilt_rad: float
    rotation_period_s: float
    orbital_phase_at_epoch_rad: float = 0.0
    seasonal_phase_offset_rad: float = 0.0
    rotation_phase_at_epoch_rad: float = 0.0

    def __post_init__(self) -> None:
        if self.semi_major_axis_m <= 0:
            raise ValueError("semi_major_axis_m must be positive")
        if not 0.0 <= self.eccentricity < 1.0:
            raise ValueError("eccentricity must be in [0, 1)")
        if self.orbital_period_s <= 0:
            raise ValueError("orbital_period_s must be positive")
        if self.rotation_period_s == 0:
            raise ValueError("rotation_period_s must be non-zero")
        if not 0.0 <= self.axial_tilt_rad <= pi:
            raise ValueError("axial_tilt_rad must be in [0, pi]")


@dataclass(frozen=True)
class SurfaceLocation:
    """A location on an ideal spherical planet, in planet-fixed coordinates."""

    latitude_rad: float
    longitude_rad: float

    def __post_init__(self) -> None:
        if not -pi / 2 <= self.latitude_rad <= pi / 2:
            raise ValueError("latitude_rad must be in [-pi/2, pi/2]")


@dataclass(frozen=True)
class SolarIllumination:
    """Geometric solar state at one location and instant."""

    elapsed_seconds: float
    orbital_true_anomaly_rad: float
    orbital_distance_m: float
    solar_declination_rad: float
    local_hour_angle_rad: float
    solar_altitude_rad: float
    direct_normal_irradiance_w_m2: float
    direct_horizontal_irradiance_w_m2: float


def _solve_kepler(mean_anomaly_rad: float, eccentricity: float) -> float:
    """Solve M = E - e sin(E) with bounded Newton iteration."""
    mean = (mean_anomaly_rad + pi) % (2.0 * pi) - pi
    eccentric = mean if eccentricity < 0.8 else (pi if mean >= 0 else -pi)
    for _ in range(32):
        residual = eccentric - eccentricity * sin(eccentric) - mean
        derivative = 1.0 - eccentricity * cos(eccentric)
        step = residual / derivative
        eccentric -= step
        if abs(step) < 1e-13:
            return eccentric
    raise ArithmeticError("Kepler equation did not converge")


def compute_solar_illumination(
    star: Star,
    planet: PlanetOrbit,
    location: SurfaceLocation,
    elapsed_seconds: float,
) -> SolarIllumination:
    """Compute geometric solar altitude and direct top-of-atmosphere flux.

    This is not local air temperature or surface temperature. The horizontal
    flux is zero when the geometric Sun is below the horizon.
    """
    if elapsed_seconds != elapsed_seconds or abs(elapsed_seconds) == float("inf"):
        raise ValueError("elapsed_seconds must be finite")

    mean_anomaly = (
        planet.orbital_phase_at_epoch_rad
        + 2.0 * pi * elapsed_seconds / planet.orbital_period_s
    )
    eccentric_anomaly = _solve_kepler(mean_anomaly, planet.eccentricity)
    true_anomaly = 2.0 * atan2(
        sqrt(1.0 - planet.eccentricity ** 2) * sin(eccentric_anomaly / 2.0),
        cos(eccentric_anomaly / 2.0),
    )
    orbital_distance = planet.semi_major_axis_m * (
        1.0 - planet.eccentricity * cos(eccentric_anomaly)
    )

    seasonal_longitude = true_anomaly + planet.seasonal_phase_offset_rad
    obliquity = planet.axial_tilt_rad
    declination = asin(
        max(-1.0, min(1.0, sin(obliquity) * sin(seasonal_longitude)))
    )
    right_ascension = atan2(
        cos(obliquity) * sin(seasonal_longitude),
        cos(seasonal_longitude),
    )

    local_sidereal_angle = (
        planet.rotation_phase_at_epoch_rad
        + 2.0 * pi * elapsed_seconds / planet.rotation_period_s
        + location.longitude_rad
    )
    raw_hour_angle = local_sidereal_angle - right_ascension
    hour_angle = atan2(sin(raw_hour_angle), cos(raw_hour_angle))

    latitude = location.latitude_rad
    sin_altitude = (
        sin(latitude) * sin(declination)
        + cos(latitude) * cos(declination) * cos(hour_angle)
    )
    altitude = asin(max(-1.0, min(1.0, sin_altitude)))

    normal_irradiance = star.luminosity_w / (
        4.0 * pi * orbital_distance * orbital_distance
    )
    horizontal_irradiance = max(0.0, sin_altitude) * normal_irradiance

    return SolarIllumination(
        elapsed_seconds=elapsed_seconds,
        orbital_true_anomaly_rad=true_anomaly,
        orbital_distance_m=orbital_distance,
        solar_declination_rad=declination,
        local_hour_angle_rad=hour_angle,
        solar_altitude_rad=altitude,
        direct_normal_irradiance_w_m2=normal_irradiance,
        direct_horizontal_irradiance_w_m2=horizontal_irradiance,
    )
