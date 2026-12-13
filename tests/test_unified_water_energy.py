import unittest

from nca.astronomy import PlanetOrbit, Star, SurfaceLocation
from nca.local_air import AirColumnProperties
from nca.soil_hydrology import SoilHydrologyProperties, SoilWaterState
from nca.shortwave_atmosphere import ShortwaveAtmosphere
from nca.surface_energy import SurfaceThermalProperties, SurfaceThermalState
from nca.vapour_thermodynamics import AirMoistureState
from nca.unified_water_energy import advance_unified_water_energy


class UnifiedWaterEnergyTests(unittest.TestCase):
    def setUp(self):
        self.star = Star(3.828e26)
        self.planet = PlanetOrbit(1.496e11, 0.0, 1.98847e30, 5.9722e24, 0.0, 86400.0)
        self.location = SurfaceLocation(0.0, 0.0)
        self.atmosphere = ShortwaveAtmosphere(0.15, 0.9, 0.5)
        self.soil_properties = SoilHydrologyProperties(100.0, 1.0, 0.0, 2.0)
        self.surface_properties = SurfaceThermalProperties(0.2, 0.95, 100000.0, 10.0)
        self.air_properties = AirColumnProperties(1.2, 10.0, 1005.0)

    def step(self, *, soil_water=5.0, vapour=0.002, air_temp=290.0,
             surface_temp=290.0, transfer=1e-9, step_seconds=10.0):
        return advance_unified_water_energy(
            star=self.star, planet=self.planet, location=self.location,
            atmosphere=self.atmosphere,
            soil_state=SoilWaterState(soil_water),
            soil_properties=self.soil_properties,
            precipitation_rate_kg_m2_s=0.0,
            surface_state=SurfaceThermalState(surface_temp),
            surface_properties=self.surface_properties,
            air_moisture_state=AirMoistureState(air_temp, vapour),
            air_properties=self.air_properties,
            vapour_transfer_coefficient_kg_m2_s_pa=transfer,
            elapsed_seconds_from_epoch=0.0, step_seconds=step_seconds,
            downwelling_longwave_w_m2=300.0,
        )

    def test_vapour_pressure_difference_drives_evaporation(self):
        dry = self.step(vapour=0.001)
        humid = self.step(vapour=0.01)
        self.assertGreater(dry.actual_evaporation_kg_m2, humid.actual_evaporation_kg_m2)
        self.assertGreater(dry.actual_evaporation_kg_m2, 0.0)

    def test_dry_soil_cannot_evaporate(self):
        result = self.step(soil_water=0.0)
        self.assertEqual(result.actual_evaporation_kg_m2, 0.0)
        self.assertEqual(result.condensation.state_after.water_vapour_kg_m2, 0.002)

    def test_evaporation_cools_surface_and_adds_air_vapour(self):
        result = self.step()
        no_evaporation = self.step(transfer=0.0)
        self.assertGreater(result.actual_evaporation_kg_m2, 0.0)
        # Solar/radiative forcing may still warm the surface; evaporation
        # must cool it relative to the otherwise identical no-evaporation step.
        self.assertLess(
            result.surface_state_after.temperature_k,
            no_evaporation.surface_state_after.temperature_k,
        )
        self.assertGreater(
            result.condensation.state_before.water_vapour_kg_m2, 0.002
        )

    def test_supersaturation_transfers_vapour_to_liquid_and_warms_air(self):
        result = self.step(vapour=0.2, transfer=0.0, surface_temp=290.0)
        self.assertGreater(result.condensation.condensed_kg_m2, 0.0)
        self.assertGreater(
            result.condensation.state_after.liquid_condensate_kg_m2, 0.0
        )
        self.assertGreater(
            result.condensation.state_after.temperature_k, 290.0
        )

    def test_water_mass_conserved_across_soil_vapour_condensate_and_losses(self):
        result = self.step(vapour=0.2)
        self.assertAlmostEqual(result.water_balance_residual_kg_m2, 0.0, places=10)
        self.assertAlmostEqual(
            result.condensation.water_mass_balance_residual_kg_m2, 0.0, places=10
        )

    def test_internal_energy_transfers_balance(self):
        result = self.step()
        self.assertAlmostEqual(result.energy_exchange_residual_j_m2, 0.0, places=8)
        self.assertAlmostEqual(
            result.latent_heat_flux_w_m2 * 10.0,
            result.actual_evaporation_kg_m2 * 2.45e6,
        )

    def test_humid_air_suppresses_evaporation(self):
        dry = self.step(vapour=0.001)
        saturated = self.step(vapour=0.02)
        self.assertGreater(dry.actual_evaporation_kg_m2, saturated.actual_evaporation_kg_m2)

    def test_invalid_transfer_coefficient_is_rejected(self):
        with self.assertRaises(ValueError):
            self.step(transfer=-1.0)


if __name__ == "__main__":
    unittest.main()
