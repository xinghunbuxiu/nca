import unittest

from nca.canopy_radiation import CanopyOpticalLayer
from nca.canopy_plant_air import CanopyPlantLayer
from nca.plant_hydraulics import PlantHydraulicProperties, PlantState
from nca.unified_environment import CanopyPatchSystem
from nca.stratified_air import AirLayer, AirLayerExchange
from nca.stratified_environment import (
    StratifiedCanopyPatchSystem, advance_stratified_environment,
)
from nca.layered_soil_surface_mosaic import LayeredSoilMosaicPatch, LayeredSoilPatchForcing
from nca.layered_soil import SoilLayerProperties, SoilLayerState
from nca.local_air import AirColumnProperties
from nca.surface_energy import SurfaceThermalProperties, SurfaceThermalState
from nca.surface_mosaic import SurfacePatchElement
from nca.surface_patch import SurfacePatchProperties, SurfacePatchState
from nca.condensate_fate import SurfaceLiquidWaterProperties, SurfaceLiquidWaterState
from nca.vapour_thermodynamics import AirMoistureState


class StratifiedEnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.air_layers = (
            AirLayer("lower_air", 0.0, 5.0,
                     AirColumnProperties(1.2, 5.0, 1005.0),
                     AirMoistureState(294.0, 0.010)),
            AirLayer("upper_air", 5.0, 10.0,
                     AirColumnProperties(1.15, 5.0, 1005.0),
                     AirMoistureState(298.0, 0.006)),
        )
        self.exchanges = (
            AirLayerExchange("lower_air", "upper_air", 0.0, 0.0),
        )

    def soil(self):
        return SoilLayerProperties(0.2, 0.45, 0.05, 2.0, 1.6, 1e-6, 1.0, 1.2e6)

    def patch(self):
        sp = SurfacePatchProperties(
            SurfaceThermalProperties(0.2, 0.95, 100000.0, 10.0),
            SurfaceLiquidWaterProperties(0.05), 0.01, 0.001,
        )
        surface = SurfacePatchElement(
            "ground", 1.0, sp,
            SurfacePatchState(SurfaceThermalState(295.0), SurfaceLiquidWaterState(0.02)),
        )
        return LayeredSoilMosaicPatch(
            surface, (self.soil(), self.soil()),
            (SoilLayerState(70.0, 290.0), SoilLayerState(40.0, 288.0)),
            5.0, 0.0001, 2.0, 2.0,
        )

    def plant(self, lai, leaf_temp):
        p = PlantHydraulicProperties(
            (0.5, 0.5), (1e-5, 1e-5), 5.0, -150.0, -1.0,
            2e-7, lai, 1e-8, 20000.0, 0.96, 0.5, 5.0,
        )
        return p, PlantState(2.0, leaf_temp)

    def canopy(self):
        p_top, s_top = self.plant(0.8, 301.0)
        p_bottom, s_bottom = self.plant(0.7, 299.0)
        optics = (
            CanopyOpticalLayer("top", 0.8, 0.5, 0.6, 0.5, 0.2),
            CanopyOpticalLayer("bottom", 0.7, 0.5, 0.6, 0.5, 0.2),
        )
        plants = (
            CanopyPlantLayer("top", p_top, s_top, 350.0),
            CanopyPlantLayer("bottom", p_bottom, s_bottom, 350.0),
        )
        base = CanopyPatchSystem("ground", optics, plants, 500.0, 100.0)
        return StratifiedCanopyPatchSystem(base, ("upper_air", "lower_air"))

    def run_step(self, canopy=None, exchanges=None):
        return advance_stratified_environment(
            patches=(self.patch(),),
            surface_forcings=(LayeredSoilPatchForcing("ground", 100.0, 30.0, 350.0),),
            canopy_systems=(canopy or self.canopy(),),
            air_layers_bottom_to_top=self.air_layers,
            adjacent_air_exchanges=exchanges or self.exchanges,
            step_seconds=10.0,
            latent_heat_vaporization_j_kg=2.45e6,
        )

    def test_surface_enters_lowest_air_and_each_leaf_stratum_enters_mapped_air(self):
        result = self.run_step()
        self.assertGreater(result.area_weighted_surface_evaporation_kg_m2, 0.0)
        self.assertGreater(result.area_weighted_plant_transpiration_kg_m2, 0.0)
        lower, upper = result.air_step.layer_steps
        self.assertGreater(lower.sensible_source_energy_j_m2, 0.0)
        self.assertGreater(lower.state_after_exchange.water_vapour_kg_m2,
                           self.air_layers[0].state.water_vapour_kg_m2)
        self.assertGreater(upper.sensible_source_energy_j_m2, 0.0)
        self.assertGreater(upper.state_after_exchange.water_vapour_kg_m2,
                           self.air_layers[1].state.water_vapour_kg_m2)
        self.assertAlmostEqual(result.water_balance_residual_kg_m2, 0.0, places=8)
        self.assertAlmostEqual(result.air_step.water_balance_residual_kg_m2, 0.0, places=10)

    def test_interlayer_exchange_occurs_after_local_sources(self):
        exchange = (AirLayerExchange("lower_air", "upper_air", 2.0, 0.001),)
        result = self.run_step(exchanges=exchange)
        lower, upper = result.air_step.layer_steps
        self.assertGreater(lower.interlayer_sensible_energy_j_m2, 0.0)
        self.assertLess(upper.interlayer_sensible_energy_j_m2, 0.0)
        self.assertAlmostEqual(
            lower.interlayer_sensible_energy_j_m2
            + upper.interlayer_sensible_energy_j_m2, 0.0, places=12,
        )
        self.assertAlmostEqual(result.air_step.sensible_exchange_residual_j_m2, 0.0, places=12)

    def test_unknown_canopy_air_mapping_is_rejected(self):
        base = self.canopy().canopy
        bad = StratifiedCanopyPatchSystem(base, ("missing_air", "lower_air"))
        with self.assertRaisesRegex(ValueError, "unknown air layer"):
            self.run_step(canopy=bad)

    def test_each_canopy_layer_requires_one_distinct_air_mapping(self):
        base = self.canopy().canopy
        bad = StratifiedCanopyPatchSystem(base, ("upper_air",))
        with self.assertRaisesRegex(ValueError, "each canopy stratum"):
            self.run_step(canopy=bad)


if __name__ == "__main__":
    unittest.main()
