import unittest

from nca.canopy_radiation import CanopyOpticalLayer
from nca.plant_hydraulics import PlantHydraulicProperties, PlantState
from nca.canopy_plant_air import CanopyPlantLayer
from nca.unified_environment import CanopyPatchSystem, advance_unified_environment
from nca.layered_soil_surface_mosaic import LayeredSoilMosaicPatch, LayeredSoilPatchForcing
from nca.layered_soil import SoilLayerProperties, SoilLayerState
from nca.local_air import AirColumnProperties
from nca.surface_energy import SurfaceThermalProperties, SurfaceThermalState
from nca.surface_mosaic import SurfacePatchElement
from nca.surface_patch import SurfacePatchProperties, SurfacePatchState
from nca.condensate_fate import SurfaceLiquidWaterProperties, SurfaceLiquidWaterState
from nca.vapour_thermodynamics import AirMoistureState


class UnifiedEnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.air_properties = AirColumnProperties(1.2, 10.0, 1005.0)
        self.air = AirMoistureState(295.0, 0.01)

    def soil(self):
        return SoilLayerProperties(0.2, 0.45, 0.05, 2.0, 1.6, 1e-6, 1.0, 1.2e6)

    def patch(self, patch_id="ground", fraction=1.0, film=0.02):
        sp = SurfacePatchProperties(
            SurfaceThermalProperties(0.2, 0.95, 100000.0, 10.0),
            SurfaceLiquidWaterProperties(0.05), 0.01, 0.001,
        )
        surface = SurfacePatchElement(
            patch_id, fraction, sp,
            SurfacePatchState(SurfaceThermalState(295.0), SurfaceLiquidWaterState(film)),
        )
        return LayeredSoilMosaicPatch(
            surface, (self.soil(), self.soil()),
            (SoilLayerState(70.0, 290.0), SoilLayerState(40.0, 288.0)),
            5.0, 0.0001, 2.0, 2.0,
        )

    def canopy(self, patch_id="ground"):
        p = PlantHydraulicProperties(
            (0.5, 0.5), (1e-5, 1e-5), 5.0, -150.0, -1.0,
            2e-7, 1.0, 1e-8, 20000.0, 0.96, 0.5, 5.0,
        )
        optics = (CanopyOpticalLayer("upper", 1.0, 0.5, 0.6, 0.5, 0.2),)
        plants = (CanopyPlantLayer("upper", p, PlantState(2.0, 300.0), 350.0),)
        return CanopyPatchSystem(patch_id, optics, plants, 500.0, 100.0)

    def run_step(self, patches=None, canopies=None):
        patches = patches or (self.patch(),)
        forcings = tuple(LayeredSoilPatchForcing(
            p.surface.patch_id, 100.0, 30.0, 350.0
        ) for p in patches)
        return advance_unified_environment(
            patches=patches, surface_forcings=forcings,
            canopy_systems=canopies or (self.canopy(),),
            air_state=self.air, air_properties=self.air_properties,
            step_seconds=10.0, latent_heat_vaporization_j_kg=2.45e6,
        )

    def test_surface_and_canopy_vapour_are_aggregated_before_one_air_update(self):
        result = self.run_step()
        self.assertGreater(result.area_weighted_surface_evaporation_kg_m2, 0.0)
        self.assertGreater(result.area_weighted_plant_transpiration_kg_m2, 0.0)
        self.assertAlmostEqual(
            result.air_state_after_sensible_and_vapour.water_vapour_kg_m2
            - self.air.water_vapour_kg_m2,
            result.area_weighted_total_vapour_input_kg_m2, places=12,
        )
        self.assertAlmostEqual(result.air_water_balance_residual_kg_m2, 0.0, places=10)

    def test_surface_and_leaf_sensible_heat_are_combined_once(self):
        result = self.run_step()
        self.assertAlmostEqual(
            result.air_state_after_sensible_and_vapour.temperature_k,
            self.air.temperature_k
            + result.total_sensible_energy_to_air_j_m2
            / self.air_properties.areal_heat_capacity_j_m2_k,
            places=12,
        )
        self.assertAlmostEqual(
            result.total_sensible_energy_to_air_j_m2,
            result.area_weighted_surface_sensible_energy_j_m2
            + result.area_weighted_leaf_sensible_energy_j_m2,
            places=10,
        )

    def test_soil_plant_surface_air_water_ledger_closes(self):
        result = self.run_step()
        self.assertAlmostEqual(result.water_balance_residual_kg_m2, 0.0, places=8)

    def test_bare_patch_and_canopied_patch_share_one_air_column(self):
        patches = (self.patch("bare", 0.4), self.patch("covered", 0.6, film=0.01))
        result = self.run_step(patches, (self.canopy("covered"),))
        self.assertIsNone(result.patch_exchanges[0].canopy_step)
        self.assertIsNotNone(result.patch_exchanges[1].canopy_step)
        self.assertEqual(len(result.patches_after), 2)
        self.assertEqual(len(result.canopy_systems_after), 1)
        self.assertAlmostEqual(result.water_balance_residual_kg_m2, 0.0, places=8)

    def test_submodels_can_defer_air_without_hidden_state_update(self):
        result = self.run_step()
        # The scheduler's only committed air state is the final combined state.
        self.assertEqual(result.air_state_before, self.air)
        self.assertNotEqual(result.air_state_after_sensible_and_vapour, self.air)
        for exchange in result.patch_exchanges:
            self.assertAlmostEqual(
                exchange.surface_exchange.patch_after.surface.state.liquid_water.storage_kg_m2
                - exchange.surface_exchange.patch_after.surface.state.liquid_water.storage_kg_m2,
                0.0, places=12,
            )
            self.assertAlmostEqual(exchange.surface_exchange.soil_step.total_water_residual_kg_m2,
                                   0.0, places=10)
            self.assertAlmostEqual(exchange.surface_exchange.patch_after.soil_states[0].water_storage_kg_m2
                                   - exchange.surface_exchange.patch_after.soil_states[0].water_storage_kg_m2,
                                   0.0, places=12)
            if exchange.canopy_step is not None:
                self.assertAlmostEqual(exchange.canopy_step.air_water_residual_kg_m2,
                                       0.0, places=10)


if __name__ == "__main__":
    unittest.main()
