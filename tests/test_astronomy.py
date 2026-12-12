import math
import unittest

from nca.astronomy import (
    PlanetOrbit,
    Star,
    SurfaceLocation,
    compute_solar_illumination,
)


class AstronomyTests(unittest.TestCase):
    def setUp(self):
        self.star = Star(luminosity_w=3.828e26)

    def planet(self, **overrides):
        values = {
            "semi_major_axis_m": 1.496e11,
            "eccentricity": 0.0,
            "central_mass_kg": 1.98847e30,
            "orbiting_mass_kg": 5.9722e24,
            "axial_tilt_rad": math.radians(23.4),
            "rotation_period_s": 86400.0,
        }
        values.update(overrides)
        return PlanetOrbit(**values)

    def test_equatorial_equinox_noon_has_sun_at_zenith(self):
        planet = self.planet(rotation_phase_at_epoch_rad=0.0)
        result = compute_solar_illumination(
            self.star, planet, SurfaceLocation(0.0, 0.0), 0.0
        )
        self.assertAlmostEqual(result.solar_altitude_rad, math.pi / 2)
        self.assertGreater(result.direct_horizontal_irradiance_w_m2, 0.0)

    def test_half_rotation_after_noon_is_geometric_night(self):
        planet = self.planet(rotation_phase_at_epoch_rad=0.0)
        result = compute_solar_illumination(
            self.star, planet, SurfaceLocation(0.0, 0.0), 43200.0
        )
        self.assertLess(result.solar_altitude_rad, 0.0)
        self.assertEqual(result.direct_horizontal_irradiance_w_m2, 0.0)

    def test_obliquity_produces_seasonal_solar_declination(self):
        tilt = math.radians(23.4)
        planet = self.planet(
            orbital_phase_at_epoch_rad=math.pi / 2,
            rotation_phase_at_epoch_rad=math.pi / 2,
            axial_tilt_rad=tilt,
        )
        result = compute_solar_illumination(
            self.star, planet, SurfaceLocation(0.0, 0.0), 0.0
        )
        self.assertAlmostEqual(result.solar_declination_rad, tilt)

    def test_elliptical_orbit_changes_distance_and_flux(self):
        planet = self.planet(eccentricity=0.1)
        perihelion = compute_solar_illumination(
            self.star, planet, SurfaceLocation(0.0, 0.0), 0.0
        )
        aphelion = compute_solar_illumination(
            self.star, planet, SurfaceLocation(0.0, 0.0),
            planet.orbital_period_s / 2.0,
        )
        self.assertAlmostEqual(
            perihelion.orbital_distance_m,
            planet.semi_major_axis_m * (1.0 - 0.1),
        )
        self.assertAlmostEqual(
            aphelion.orbital_distance_m,
            planet.semi_major_axis_m * (1.0 + 0.1),
        )
        self.assertGreater(
            perihelion.direct_normal_irradiance_w_m2,
            aphelion.direct_normal_irradiance_w_m2,
        )

    def test_longitude_changes_local_solar_time(self):
        planet = self.planet(rotation_phase_at_epoch_rad=0.0)
        prime_meridian = compute_solar_illumination(
            self.star, planet, SurfaceLocation(0.0, 0.0), 0.0
        )
        quarter_turn_east = compute_solar_illumination(
            self.star, planet, SurfaceLocation(0.0, math.pi / 2), 0.0
        )
        self.assertGreater(prime_meridian.solar_altitude_rad,
                           quarter_turn_east.solar_altitude_rad)

    def test_invalid_physical_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            Star(luminosity_w=0.0)
        with self.assertRaises(ValueError):
            self.planet(eccentricity=1.0)
        with self.assertRaises(ValueError):
            self.planet(rotation_period_s=0.0)
        with self.assertRaises(ValueError):
            self.planet(central_mass_kg=float("nan"))
        with self.assertRaises(ValueError):
            SurfaceLocation(math.pi, 0.0)

    def test_non_finite_time_is_rejected(self):
        with self.assertRaises(ValueError):
            compute_solar_illumination(
                self.star, self.planet(), SurfaceLocation(0.0, 0.0), math.inf
            )


if __name__ == "__main__":
    unittest.main()
