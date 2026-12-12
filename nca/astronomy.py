"""Keplerian orbital and geometric solar-illumination calculations."""
from __future__ import annotations

from dataclasses import dataclass
from math import asin, atan2, cos, isfinite, pi, sin, sqrt

GRAVITATIONAL_CONSTANT_M3_KG_S2 = 6.67430e-11


@dataclass(frozen=True)
class Star:
    luminosity_w: float

    def __post_init__(self) -> None:
        if not isfinite(self.luminosity_w) or self.luminosity_w <= 0:
            raise ValueError("luminosity_w must be finite and positive")


@dataclass(frozen=True)
class PlanetOrbit:
    semi_major_axis_m: float
    eccentricity: float
    central_mass_kg: float
    orbiting_mass_kg: float
    axial_tilt_rad: float
    rotation_period_s: float
    orbital_phase_at_epoch_rad: float = 0.0
    seasonal_phase_offset_rad: float = 0.0
    rotation_phase_at_epoch_rad: float = 0.0

    def __post_init__(self) -> None:
        numeric = (
            self.semi_major_axis_m, self.eccentricity, self.central_mass_kg,
            self.orbiting_mass_kg, self.axial_tilt_rad, self.rotation_period_s,
            self.orbital_phase_at_epoch_rad, self.seasonal_phase_offset_rad,
            self.rotation_phase_at_epoch_rad,
        )
        if not all(isfinite(value) for value in numeric):
            raise ValueError("planet orbital parameters must be finite")
        if self.semi_major_axis_m <= 0:
            raise ValueError("semi_major_axis_m must be positive")
        if not 0.0 <= self.eccentricity < 1.0:
            raise ValueError("eccentricity must be in [0, 1)")
        if self.central_mass_kg <= 0 or self.orbiting_mass_kg <= 0:
            raise ValueError("orbital masses must be positive")
        if self.rotation_period_s == 0:
            raise ValueError("rotation_period_s must be non-zero")
        if not 0.0 <= self.axial_tilt_rad <= pi:
            raise ValueError("axial_tilt_rad must be in [0, pi]")

    @property
    def orbital_period_s(self) -> float:
        gravitational_parameter = GRAVITATIONAL_CONSTANT_M3_KG_S2 * (
            self.central_mass_kg + self.orbiting_mass_kg
        )
        return 2.0 * pi * sqrt(
            self.semi_major_axis_m ** 3 / gravitational_parameter
        )


@dataclass(frozen=True)
class SurfaceLocation:
    latitude_rad: float
    longitude_rad: float

    def __post_init__(self) -> None:
        if not isfinite(self.latitude_rad) or not isfinite(self.longitude_rad):
            raise ValueError("surface coordinates must be finite")
        if not -pi / 2 <= self.latitude_rad <= pi / 2:
            raise ValueError("latitude_rad must be in [-pi/2, pi/2]")


@dataclass(frozen=True)
class SolarIllumination:
    elapsed_seconds: float
    orbital_true_anomaly_rad: float
    orbital_distance_m: float
    solar_declination_rad: float
    local_hour_angle_rad: float
    solar_altitude_rad: float
    direct_normal_irradiance_w_m2: float
    direct_horizontal_irradiance_w_m2: float


def _solve_kepler(mean_anomaly_rad: float, eccentricity: float) -> float:
    mean = (mean_anomaly_rad + pi) % (2.0 * pi) - pi
    eccentric = mean if eccentricity < 0.8 else (pi if mean >= 0 else -pi)
    for _ in range(64):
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
    if not isfinite(elapsed_seconds):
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
