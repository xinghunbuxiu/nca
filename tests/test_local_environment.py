import math
import unittest

from nca.astronomy import PlanetOrbit, Star, SurfaceLocation
from nca.local_environment import advance_local_surface
from nca.shortwave_atmosphere import ShortwaveAtmosphere
from nca.surface_energy import SurfaceThermalProperties, SurfaceThermalState


class LocalEnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.star = Star(3.828e26)
        self.planet = PlanetOrbit(
            semi_major_axis_m=1.496e11,
            eccentricity=0.0,
            central_mass_kg=1.98847e30,
            orbiting_mass_kg=5.9722e24,
            axial_tilt_rad=0.0,
            rotation_period_s=86400.0,
        )
        self.atmosphere = ShortwaveAtmosphere(0.15, 0.9, 0.5)
        self.properties = SurfaceThermalProperties(
            albedo=0.2,
            emissivity=0.95,
            areal_heat_capacity_j_m2_k=100000.0,
            sensible_heat_transfer_w_m2_k=0.0,
        )

    def step(self, elapsed, longitude=0.0):
        return advance_local_surface(
            star=self.star,
            planet=self.planet,
            location=SurfaceLocation(0.0, longitude),
            atmosphere=self.atmosphere,
            thermal_state=SurfaceThermalState(280.0),
            thermal_properties=self.properties,
            elapsed_seconds_from_epoch=elapsed,
            step_seconds=60.0,
            air_temperature_k=280.0,
            downwelling_longwave_w_m2=0.0,
        )

    def test_daylight_reaches_surface_through_atmosphere(self):
        result = self.step(0.0)
        self.assertGreater(result.shortwave.direct_horizontal_w_m2, 0.0)
        self.assertGreater(result.shortwave.diffuse_horizontal_w_m2, 0.0)
        self.assertGreater(
            result.surface_energy.temperature_after_k,
            result.surface_energy.temperature_before_k,
        )

    def test_night_has_no_solar_shortwave_and_surface_cools(self):
        result = self.step(43200.0)
        self.assertEqual(result.shortwave.direct_horizontal_w_m2, 0.0)
        self.assertEqual(result.shortwave.diffuse_horizontal_w_m2, 0.0)
        self.assertLess(
            result.surface_energy.temperature_after_k,
            result.surface_energy.temperature_before_k,
        )

    def test_longitude_changes_local_surface_solar_input(self):
        noon = self.step(0.0, longitude=0.0)
        sunrise_side = self.step(0.0, longitude=math.pi / 2)
        self.assertGreater(
            noon.shortwave.direct_horizontal_w_m2,
            sunrise_side.shortwave.direct_horizontal_w_m2,
        )

    def test_non_solar_fluxes_remain_explicit_inputs(self):
        result = advance_local_surface(
            star=self.star,
            planet=self.planet,
            location=SurfaceLocation(0.0, 0.0),
            atmosphere=self.atmosphere,
            thermal_state=SurfaceThermalState(280.0),
            thermal_properties=self.properties,
            elapsed_seconds_from_epoch=0.0,
            step_seconds=60.0,
            air_temperature_k=280.0,
            downwelling_longwave_w_m2=250.0,
            latent_heat_flux_w_m2=30.0,
            ground_heat_flux_w_m2=-10.0,
        )
        self.assertEqual(result.surface_energy.latent_heat_flux_w_m2, 30.0)
        self.assertEqual(result.surface_energy.ground_heat_flux_w_m2, -10.0)


if __name__ == "__main__":
    unittest.main()
