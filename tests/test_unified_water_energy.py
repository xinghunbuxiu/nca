import unittest

from nca.astronomy import PlanetOrbit, Star, SurfaceLocation
from nca.condensate_fate import (
    CondensateSettlingProperties, SurfaceLiquidWaterProperties,
    SurfaceLiquidWaterState,
)
from nca.local_air import AirColumnProperties
from nca.soil_hydrology import SoilHydrologyProperties, SoilWaterState
from nca.shortwave_atmosphere import ShortwaveAtmosphere
from nca.surface_energy import SurfaceThermalProperties, SurfaceThermalState
from nca.surface_patch import SurfacePatchProperties, SurfacePatchState
from nca.vapour_thermodynamics import AirMoistureState
from nca.unified_water_energy import advance_unified_water_energy


class UnifiedWaterEnergyTests(unittest.TestCase):
    def setUp(self):
        self.star = Star(3.828e26)
        self.planet = PlanetOrbit(1.496e11, 0.0, 1.98847e30, 5.9722e24, 0.0, 86400.0)
        self.location = SurfaceLocation(0.0, 0.0)
        self.atmosphere = ShortwaveAtmosphere(0.15, 0.9, 0.5)
        self.soil_properties = SoilHydrologyProperties(100.0, 1.0, 0.0, 2.0)
        self.surface_patch_properties = SurfacePatchProperties(
            thermal=SurfaceThermalProperties(0.2, 0.95, 100000.0, 10.0),
            liquid_water=SurfaceLiquidWaterProperties(0.1),
            momentum_roughness_length_m=0.1,
            scalar_roughness_length_m=0.01,
        )
        self.air_properties = AirColumnProperties(1.2, 10.0, 1005.0)
        self.settling = CondensateSettlingProperties(
            droplet_radius_m=10e-6,
            liquid_water_density_kg_m3=1000.0,
            air_dynamic_viscosity_pa_s=1.81e-5,
            air_density_kg_m3=1.2,
            column_depth_m=10.0,
        )

    def step(self, *, soil_water=5.0, vapour=0.002, air_temp=290.0,
             surface_temp=290.0, surface_liquid=0.0, wind=2.0,
             step_seconds=10.0, patch_properties=None):
        return advance_unified_water_energy(
            star=self.star, planet=self.planet, location=self.location,
            atmosphere=self.atmosphere,
            soil_state=SoilWaterState(soil_water),
            soil_properties=self.soil_properties,
            precipitation_rate_kg_m2_s=0.0,
            surface_patch_state=SurfacePatchState(
                thermal=SurfaceThermalState(surface_temp),
                liquid_water=SurfaceLiquidWaterState(surface_liquid),
            ),
            surface_patch_properties=patch_properties or self.surface_patch_properties,
            air_moisture_state=AirMoistureState(air_temp, vapour),
            air_properties=self.air_properties,
            wind_speed_m_s=wind,
            measurement_height_m=2.0,
            condensate_settling_properties=self.settling,
            elapsed_seconds_from_epoch=0.0, step_seconds=step_seconds,
            downwelling_longwave_w_m2=300.0,
        )

    def test_vapour_pressure_difference_drives_evaporation(self):
        dry = self.step(vapour=0.001)
        humid = self.step(vapour=0.01)
        self.assertGreater(dry.actual_evaporation_kg_m2, humid.actual_evaporation_kg_m2)
        self.assertGreater(dry.actual_evaporation_kg_m2, 0.0)

    def test_dry_soil_and_dry_surface_cannot_evaporate(self):
        result = self.step(soil_water=0.0, surface_liquid=0.0)
        self.assertEqual(result.actual_evaporation_kg_m2, 0.0)
        self.assertEqual(result.condensation.state_after.water_vapour_kg_m2, 0.002)

    def test_evaporation_cools_surface_and_adds_air_vapour(self):
        result = self.step()
        no_evaporation = self.step(wind=0.0001)
        self.assertGreater(result.actual_evaporation_kg_m2, 0.0)
        self.assertLess(
            result.surface_state_after.temperature_k,
            no_evaporation.surface_state_after.temperature_k,
        )
        self.assertGreater(
            result.condensation.state_before.water_vapour_kg_m2, 0.002
        )

    def test_surface_film_uses_shared_transfer_demand_before_soil(self):
        result = self.step(surface_liquid=0.1)
        self.assertGreater(result.surface_film_evaporation_kg_m2, 0.0)
        self.assertEqual(result.soil_evaporation_kg_m2, 0.0)
        self.assertAlmostEqual(
            result.latent_heat_flux_w_m2 * 10.0,
            result.actual_evaporation_kg_m2 * 2.45e6,
        )

    def test_wind_speed_controls_transfer_and_evaporation(self):
        low = self.step(wind=1.0)
        high = self.step(wind=4.0)
        self.assertGreater(high.vapour_transfer.aerodynamic_resistance_s_m, 0.0)
        self.assertLess(
            high.vapour_transfer.aerodynamic_resistance_s_m,
            low.vapour_transfer.aerodynamic_resistance_s_m,
        )
        self.assertGreater(high.actual_evaporation_kg_m2, low.actual_evaporation_kg_m2)

    def test_supersaturation_condenses_and_condensate_settles(self):
        result = self.step(vapour=0.2, surface_temp=290.0)
        self.assertGreater(result.condensation.condensed_kg_m2, 0.0)
        self.assertGreater(result.condensate_fate.deposited_kg_m2, 0.0)
        self.assertGreater(result.surface_liquid_state_after.storage_kg_m2, 0.0)

    def test_water_mass_conserved_across_all_stores_and_runoff(self):
        result = self.step(vapour=0.2, surface_liquid=0.003)
        self.assertAlmostEqual(result.water_balance_residual_kg_m2, 0.0, places=10)
        self.assertAlmostEqual(
            result.condensation.water_mass_balance_residual_kg_m2, 0.0, places=10
        )
        self.assertAlmostEqual(
            result.condensate_fate.water_balance_residual_kg_m2, 0.0, places=10
        )

    def test_internal_energy_transfers_balance(self):
        result = self.step()
        self.assertAlmostEqual(result.energy_exchange_residual_j_m2, 0.0, places=8)
        self.assertAlmostEqual(
            result.latent_heat_flux_w_m2 * 10.0,
            result.actual_evaporation_kg_m2 * 2.45e6,
        )

    def test_patch_roughness_controls_integrated_evaporation(self):
        smoother = SurfacePatchProperties(
            thermal=self.surface_patch_properties.thermal,
            liquid_water=self.surface_patch_properties.liquid_water,
            momentum_roughness_length_m=0.001,
            scalar_roughness_length_m=0.0001,
        )
        rougher = SurfacePatchProperties(
            thermal=self.surface_patch_properties.thermal,
            liquid_water=self.surface_patch_properties.liquid_water,
            momentum_roughness_length_m=0.1,
            scalar_roughness_length_m=0.01,
        )
        smooth_result = self.step(patch_properties=smoother)
        rough_result = self.step(patch_properties=rougher)
        self.assertGreater(
            smooth_result.vapour_transfer.aerodynamic_resistance_s_m,
            rough_result.vapour_transfer.aerodynamic_resistance_s_m,
        )
        self.assertGreater(
            rough_result.actual_evaporation_kg_m2,
            smooth_result.actual_evaporation_kg_m2,
        )

    def test_patch_roughness_must_be_below_measurement_height(self):
        with self.assertRaises(ValueError):
            self.step(patch_properties=SurfacePatchProperties(
                thermal=self.surface_patch_properties.thermal,
                liquid_water=self.surface_patch_properties.liquid_water,
                momentum_roughness_length_m=2.1,
                scalar_roughness_length_m=0.01,
            ))

    def test_surface_patch_state_cannot_exceed_retention_capacity(self):
        with self.assertRaises(ValueError):
            advance_unified_water_energy(
                star=self.star, planet=self.planet, location=self.location,
                atmosphere=self.atmosphere,
                soil_state=SoilWaterState(5.0),
                soil_properties=self.soil_properties,
                precipitation_rate_kg_m2_s=0.0,
                surface_patch_state=SurfacePatchState(
                    thermal=SurfaceThermalState(290.0),
                    liquid_water=SurfaceLiquidWaterState(0.2),
                ),
                surface_patch_properties=self.surface_patch_properties,
                air_moisture_state=AirMoistureState(290.0, 0.002),
                air_properties=self.air_properties,
                wind_speed_m_s=2.0, measurement_height_m=2.0,
                condensate_settling_properties=self.settling,
                elapsed_seconds_from_epoch=0.0, step_seconds=10.0,
                downwelling_longwave_w_m2=300.0,
            )


if __name__ == "__main__":
    unittest.main()
