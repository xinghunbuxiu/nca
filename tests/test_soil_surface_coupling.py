import unittest

from nca.astronomy import PlanetOrbit, Star, SurfaceLocation
from nca.soil_hydrology import (
    SoilHydrologyProperties, SoilWaterForcing, SoilWaterState,
)
from nca.soil_surface_coupling import (
    LATENT_HEAT_VAPORIZATION_WATER_J_KG,
    advance_soil_surface,
)
from nca.shortwave_atmosphere import ShortwaveAtmosphere
from nca.surface_energy import SurfaceThermalProperties, SurfaceThermalState


class SoilSurfaceCouplingTests(unittest.TestCase):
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
        self.soil_properties = SoilHydrologyProperties(
            water_capacity_kg_m2=100.0,
            infiltration_capacity_kg_m2_s=1.0,
            saturated_drainage_rate_kg_m2_s=0.0,
            drainage_exponent=2.0,
        )
        self.thermal_properties = SurfaceThermalProperties(
            albedo=0.2, emissivity=0.95,
            areal_heat_capacity_j_m2_k=100000.0,
            sensible_heat_transfer_w_m2_k=0.0,
        )

    def run_step(self, storage, demand, latent_heat=LATENT_HEAT_VAPORIZATION_WATER_J_KG):
        return advance_soil_surface(
            star=self.star, planet=self.planet,
            location=SurfaceLocation(0.0, 0.0),
            atmosphere=self.atmosphere,
            soil_state=SoilWaterState(storage),
            soil_properties=self.soil_properties,
            soil_forcing=SoilWaterForcing(0.0, demand),
            thermal_state=SurfaceThermalState(280.0),
            thermal_properties=self.thermal_properties,
            elapsed_seconds_from_epoch=0.0, step_seconds=10.0,
            air_temperature_k=280.0,
            downwelling_longwave_w_m2=0.0,
            latent_heat_vaporization_j_kg=latent_heat,
        )

    def test_actual_evaporation_sets_latent_heat_flux(self):
        result = self.run_step(storage=2.0, demand=0.1)
        self.assertAlmostEqual(result.soil_water.evaporation_kg_m2, 1.0)
        self.assertAlmostEqual(result.actual_evaporation_rate_kg_m2_s, 0.1)
        self.assertAlmostEqual(
            result.latent_heat_flux_w_m2, 0.1 * LATENT_HEAT_VAPORIZATION_WATER_J_KG
        )
        self.assertAlmostEqual(
            result.environment.surface_energy.latent_heat_flux_w_m2,
            result.latent_heat_flux_w_m2,
        )
        self.assertAlmostEqual(result.soil_state_after.water_storage_kg_m2, 1.0)

    def test_dry_soil_has_no_evaporative_cooling(self):
        result = self.run_step(storage=0.0, demand=1.0)
        self.assertEqual(result.soil_water.evaporation_kg_m2, 0.0)
        self.assertEqual(result.latent_heat_flux_w_m2, 0.0)

    def test_water_limited_evaporation_limits_cooling(self):
        wet = self.run_step(storage=10.0, demand=1.0)
        dry = self.run_step(storage=1.0, demand=1.0)
        self.assertGreater(wet.latent_heat_flux_w_m2, dry.latent_heat_flux_w_m2)
        self.assertLess(
            wet.thermal_state_after.temperature_k,
            dry.thermal_state_after.temperature_k,
        )

    def test_invalid_latent_heat_is_rejected(self):
        with self.assertRaises(ValueError):
            self.run_step(storage=1.0, demand=0.1, latent_heat=0.0)


if __name__ == "__main__":
    unittest.main()
