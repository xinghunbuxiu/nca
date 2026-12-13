import unittest

from nca.condensate_fate import (
    SurfaceLiquidWaterProperties, SurfaceLiquidWaterState,
)
from nca.local_air import AirColumnProperties
from nca.soil_hydrology import SoilHydrologyProperties, SoilWaterState
from nca.surface_energy import SurfaceThermalProperties, SurfaceThermalState
from nca.surface_mosaic import SurfacePatchElement
from nca.surface_mosaic_air import (
    MosaicPatchEnergyForcing, MosaicWaterPatch,
    advance_surface_mosaic_shared_air,
)
from nca.surface_patch import SurfacePatchProperties, SurfacePatchState
from nca.vapour_thermodynamics import AirMoistureState


class SurfaceMosaicSharedAirTests(unittest.TestCase):
    def setUp(self):
        self.air_properties = AirColumnProperties(1.2, 10.0, 1005.0)

    def patch(self, patch_id, fraction, *, albedo, capacity, roughness,
              soil_water=5.0, film_water=0.01, wind=2.0, precipitation=0.0):
        props = SurfacePatchProperties(
            thermal=SurfaceThermalProperties(albedo, 0.95, capacity, 10.0),
            liquid_water=SurfaceLiquidWaterProperties(0.05),
            momentum_roughness_length_m=roughness,
            scalar_roughness_length_m=roughness / 10.0,
        )
        surface = SurfacePatchElement(
            patch_id, fraction, props,
            SurfacePatchState(
                SurfaceThermalState(290.0),
                SurfaceLiquidWaterState(film_water),
            ),
        )
        return MosaicWaterPatch(
            surface=surface,
            soil_state=SoilWaterState(soil_water),
            soil_properties=SoilHydrologyProperties(10.0, 1.0, 0.0, 2.0),
            precipitation_rate_kg_m2_s=precipitation,
            wind_speed_m_s=wind,
            measurement_height_m=2.0,
        )

    def forcing(self, patch_id):
        return MosaicPatchEnergyForcing(
            patch_id, 500.0, 100.0, 300.0, 0.0
        )

    def advance(self, patches, *, vapour=0.002, step=10.0):
        return advance_surface_mosaic_shared_air(
            patches=patches,
            forcings=tuple(self.forcing(p.surface.patch_id) for p in patches),
            air_state=AirMoistureState(290.0, vapour),
            air_properties=self.air_properties,
            step_seconds=step,
        )

    def test_patch_evaporation_is_area_weighted_into_shared_air_once(self):
        patches = (
            self.patch("fine", 0.25, albedo=0.1, capacity=50000.0,
                       roughness=0.001, wind=1.0),
            self.patch("rough", 0.75, albedo=0.7, capacity=200000.0,
                       roughness=0.1, wind=3.0),
        )
        result = self.advance(patches)
        self.assertGreater(result.area_weighted_evaporation_kg_m2, 0.0)
        self.assertAlmostEqual(
            result.air_state_after_sensible.water_vapour_kg_m2 - 0.002,
            result.area_weighted_evaporation_kg_m2,
            places=12,
        )
        expected = sum(
            p.surface.area_fraction * e.actual_evaporation_kg_m2
            for p, e in zip(patches, result.patch_exchanges)
        )
        self.assertAlmostEqual(result.area_weighted_evaporation_kg_m2, expected)

    def test_each_patch_has_independent_evaporation_and_temperature(self):
        patches = (
            self.patch("wet", 0.5, albedo=0.1, capacity=50000.0,
                       roughness=0.001, film_water=0.04, wind=3.0),
            self.patch("dry", 0.5, albedo=0.8, capacity=200000.0,
                       roughness=0.1, film_water=0.0, soil_water=0.0, wind=1.0),
        )
        result = self.advance(patches)
        first, second = result.patch_exchanges
        self.assertGreater(first.actual_evaporation_kg_m2, second.actual_evaporation_kg_m2)
        self.assertNotEqual(
            first.patch_after.surface.state.thermal.temperature_k,
            second.patch_after.surface.state.thermal.temperature_k,
        )

    def test_shared_air_sensible_exchange_is_area_weighted_and_single_update(self):
        patches = (
            self.patch("a", 0.4, albedo=0.2, capacity=100000.0, roughness=0.01),
            self.patch("b", 0.6, albedo=0.6, capacity=150000.0, roughness=0.05),
        )
        result = self.advance(patches)
        expected = sum(
            p.surface.area_fraction * e.surface_energy_step.sensible_heat_flux_w_m2
            for p, e in zip(patches, result.patch_exchanges)
        )
        self.assertAlmostEqual(result.area_weighted_sensible_heat_flux_w_m2, expected)
        expected_temperature = (
            290.0
            + expected * 10.0 / self.air_properties.areal_heat_capacity_j_m2_k
        )
        self.assertAlmostEqual(
            result.air_state_after_sensible.temperature_k,
            expected_temperature,
        )

    def test_shared_air_condenses_once_after_all_patch_fluxes(self):
        patches = (
            self.patch("a", 0.5, albedo=0.2, capacity=100000.0, roughness=0.01),
            self.patch("b", 0.5, albedo=0.6, capacity=150000.0, roughness=0.05),
        )
        result = self.advance(patches, vapour=0.2)
        self.assertGreater(result.condensation.condensed_kg_m2, 0.0)
        self.assertLessEqual(
            result.condensation.diagnostics_after.relative_humidity,
            1.0 + 1e-10,
        )

    def test_total_water_is_conserved_across_patches_and_shared_air(self):
        patches = (
            self.patch("a", 0.3, albedo=0.2, capacity=100000.0,
                       roughness=0.01, precipitation=0.001),
            self.patch("b", 0.7, albedo=0.6, capacity=150000.0,
                       roughness=0.05, precipitation=0.002),
        )
        result = self.advance(patches, vapour=0.2)
        self.assertAlmostEqual(result.water_balance_residual_kg_m2, 0.0, places=10)
        for exchange in result.patch_exchanges:
            self.assertAlmostEqual(
                exchange.soil_step.mass_balance_residual_kg_m2, 0.0, places=12
            )


    def test_remaining_surface_film_infiltrates_into_its_own_soil_bucket(self):
        patch = self.patch(
            "infiltration", 1.0, albedo=0.2, capacity=100000.0,
            roughness=0.01, soil_water=5.0, film_water=0.01,
        )
        patch = MosaicWaterPatch(
            surface=patch.surface,
            soil_state=patch.soil_state,
            soil_properties=SoilHydrologyProperties(10.0, 0.0005, 0.0, 2.0),
            precipitation_rate_kg_m2_s=0.0,
            wind_speed_m_s=patch.wind_speed_m_s,
            measurement_height_m=patch.measurement_height_m,
        )
        result = self.advance((patch,), vapour=0.002)
        exchange = result.patch_exchanges[0]
        self.assertGreater(exchange.film_infiltration_kg_m2, 0.0)
        self.assertLessEqual(exchange.film_infiltration_kg_m2, 0.005)
        self.assertAlmostEqual(
            exchange.patch_after.soil_state.water_storage_kg_m2,
            exchange.soil_step.storage_after_kg_m2 + exchange.film_infiltration_kg_m2,
        )
        self.assertAlmostEqual(result.water_balance_residual_kg_m2, 0.0, places=10)

    def test_area_fraction_must_sum_to_one(self):
        patches = (
            self.patch("a", 0.4, albedo=0.2, capacity=100000.0, roughness=0.01),
            self.patch("b", 0.4, albedo=0.6, capacity=150000.0, roughness=0.05),
        )
        with self.assertRaises(ValueError):
            self.advance(patches)

    def test_internal_evaporation_and_sensible_energy_exchange_balance(self):
        patches = (
            self.patch("a", 0.5, albedo=0.2, capacity=100000.0, roughness=0.01),
            self.patch("b", 0.5, albedo=0.6, capacity=150000.0, roughness=0.05),
        )
        result = self.advance(patches)
        self.assertAlmostEqual(result.energy_exchange_residual_j_m2, 0.0, places=8)


if __name__ == "__main__":
    unittest.main()
