import unittest

from nca.astronomy import PlanetOrbit, Star, SurfaceLocation
from nca.local_air import AirColumnProperties, AirColumnState
from nca.soil_air_coupling import advance_soil_surface_air
from nca.soil_hydrology import SoilHydrologyProperties, SoilWaterForcing, SoilWaterState
from nca.shortwave_atmosphere import ShortwaveAtmosphere
from nca.surface_energy import SurfaceThermalProperties, SurfaceThermalState


class LocalAirCouplingTests(unittest.TestCase):
    def setUp(self):
        self.star = Star(3.828e26)
        self.planet = PlanetOrbit(1.496e11, 0.0, 1.98847e30, 5.9722e24, 0.0, 86400.0)
        self.atmosphere = ShortwaveAtmosphere(0.15, 0.9, 0.5)
        self.soil_props = SoilHydrologyProperties(100.0, 1.0, 0.0, 2.0)
        self.surface_props = SurfaceThermalProperties(0.2, 0.95, 100000.0, 10.0)
        self.air_props = AirColumnProperties(1.2, 10.0, 1005.0)

    def step(self, air_temp=280.0, soil_water=5.0, evap_demand=0.00001):
        return advance_soil_surface_air(
            star=self.star, planet=self.planet, location=SurfaceLocation(0.0, 0.0),
            atmosphere=self.atmosphere,
            soil_state=SoilWaterState(soil_water), soil_properties=self.soil_props,
            soil_forcing=SoilWaterForcing(0.0, evap_demand),
            surface_state=SurfaceThermalState(290.0),
            surface_properties=self.surface_props,
            air_state=AirColumnState(air_temp, 0.002),
            air_properties=self.air_props,
            elapsed_seconds_from_epoch=0.0, step_seconds=10.0,
            downwelling_longwave_w_m2=300.0,
        )

    def test_sensible_exchange_is_equal_and_opposite(self):
        result = self.step()
        surface = result.soil_surface.environment.surface_energy
        self.assertAlmostEqual(
            surface.sensible_heat_flux_w_m2 * 10.0,
            result.air.sensible_heat_received_j_m2,
        )
        self.assertGreater(result.air.state_after.temperature_k, 280.0)

    def test_evaporated_soil_water_enters_air_vapour_store(self):
        result = self.step(soil_water=5.0, evap_demand=0.00001)
        evaporated = result.soil_surface.soil_water.evaporation_kg_m2
        self.assertAlmostEqual(result.air.water_vapour_added_kg_m2, evaporated)
        self.assertAlmostEqual(
            result.air.state_after.water_vapour_kg_m2,
            0.002 + evaporated,
        )

    def test_dry_soil_does_not_add_vapour(self):
        result = self.step(soil_water=0.0, evap_demand=0.01)
        self.assertEqual(result.air.water_vapour_added_kg_m2, 0.0)

    def test_latent_energy_is_tracked_separately(self):
        result = self.step()
        self.assertAlmostEqual(
            result.air.latent_energy_stored_j_m2,
            result.soil_surface.latent_heat_flux_w_m2 * 10.0,
        )

    def test_air_temperature_is_a_state_not_external_forcing(self):
        cold_air = self.step(air_temp=270.0)
        warm_air = self.step(air_temp=285.0)
        self.assertNotEqual(
            cold_air.soil_surface.environment.surface_energy.sensible_heat_flux_w_m2,
            warm_air.soil_surface.environment.surface_energy.sensible_heat_flux_w_m2,
        )


if __name__ == "__main__":
    unittest.main()
