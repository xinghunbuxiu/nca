import unittest

from nca.condensate_fate import SurfaceLiquidWaterProperties, SurfaceLiquidWaterState
from nca.layered_soil import SoilLayerProperties, SoilLayerState
from nca.local_air import AirColumnProperties
from nca.surface_energy import SurfaceThermalProperties, SurfaceThermalState
from nca.surface_mosaic import SurfacePatchElement
from nca.surface_patch import SurfacePatchProperties, SurfacePatchState
from nca.vapour_thermodynamics import AirMoistureState
from nca.layered_soil_surface_mosaic import (
    LayeredSoilMosaicPatch, LayeredSoilPatchForcing,
    advance_layered_soil_surface_mosaic,
)


class LayeredSoilSurfaceMosaicTests(unittest.TestCase):
    def setUp(self):
        self.air = AirColumnProperties(1.2, 10.0, 1005.0)

    def soil_layer(self, thickness=0.2, conductivity=1e-6, thermal=1.0):
        return SoilLayerProperties(
            thickness, 0.45, 0.05, 2.0, 1.6, conductivity, thermal, 1.2e6
        )

    def patch(self, patch_id="p", fraction=1.0, *, film=0.02, water1=50.0,
              water2=30.0, surface_temp=295.0, soil_temp=285.0, rain=0.0,
              conductance=5.0):
        surface_props = SurfacePatchProperties(
            SurfaceThermalProperties(0.2, 0.95, 100000.0, 10.0),
            SurfaceLiquidWaterProperties(0.05), 0.01, 0.001,
        )
        surface = SurfacePatchElement(
            patch_id, fraction, surface_props,
            SurfacePatchState(SurfaceThermalState(surface_temp), SurfaceLiquidWaterState(film)),
        )
        return LayeredSoilMosaicPatch(
            surface, (self.soil_layer(), self.soil_layer(thermal=1.5)),
            (SoilLayerState(water1, soil_temp), SoilLayerState(water2, soil_temp - 2.0)),
            conductance, rain, 2.0, 2.0,
        )

    def forcing(self, patch_id, bottom=0.0):
        return LayeredSoilPatchForcing(patch_id, 0.0, 0.0, 0.0, bottom)

    def advance(self, patches, *, vapour=0.002, seconds=10.0):
        return advance_layered_soil_surface_mosaic(
            patches=patches,
            forcings=tuple(self.forcing(p.surface.patch_id) for p in patches),
            air_state=AirMoistureState(290.0, vapour),
            air_properties=self.air, step_seconds=seconds,
        )

    def test_surface_film_and_rain_enter_top_layer_and_water_closes(self):
        patch = self.patch(film=0.02, rain=0.001)
        result = self.advance((patch,), vapour=0.002)
        exchange = result.patch_exchanges[0]
        self.assertGreater(exchange.infiltration_kg_m2, 0.0)
        self.assertAlmostEqual(result.water_balance_residual_kg_m2, 0.0, places=9)
        self.assertAlmostEqual(exchange.soil_step.total_water_residual_kg_m2, 0.0, places=9)

    def test_surface_and_topsoil_exchange_equal_and_opposite_heat(self):
        patch = self.patch(surface_temp=300.0, soil_temp=280.0, conductance=4.0)
        result = self.advance((patch,), seconds=30.0)
        exchange = result.patch_exchanges[0]
        expected = 4.0 * (300.0 - 280.0) * 30.0
        self.assertAlmostEqual(exchange.surface_to_soil_heat_j_m2, expected)
        self.assertAlmostEqual(exchange.soil_step.top_heat_energy_j_m2, expected)
        self.assertAlmostEqual(result.interface_energy_residual_j_m2, 0.0, places=9)
        self.assertLess(exchange.patch_after.surface.state.thermal.temperature_k, 300.0)
        self.assertGreater(exchange.patch_after.soil_states[0].temperature_k, 280.0)

    def test_bottom_drainage_and_bottom_heat_are_explicit(self):
        patch = self.patch(water1=80.0, water2=80.0)
        result = advance_layered_soil_surface_mosaic(
            patches=(patch,), forcings=(self.forcing("p", bottom=15.0),),
            air_state=AirMoistureState(290.0, 0.002),
            air_properties=self.air, step_seconds=20.0,
        )
        self.assertGreaterEqual(result.area_weighted_bottom_drainage_kg_m2, 0.0)
        self.assertAlmostEqual(result.patch_exchanges[0].soil_step.bottom_heat_energy_j_m2, 300.0)
        self.assertAlmostEqual(result.water_balance_residual_kg_m2, 0.0, places=8)

    def test_area_weighted_shared_air_updates_once_for_multiple_patches(self):
        patches = (self.patch("a", 0.4), self.patch("b", 0.6, film=0.005))
        result = self.advance(patches)
        expected = sum(p.surface.area_fraction * e.actual_evaporation_kg_m2
                       for p, e in zip(patches, result.patch_exchanges))
        self.assertAlmostEqual(result.area_weighted_evaporation_kg_m2, expected)
        self.assertAlmostEqual(result.air_state_after_sensible.water_vapour_kg_m2 - 0.002, expected)
        self.assertAlmostEqual(result.water_balance_residual_kg_m2, 0.0, places=8)

    def test_invalid_patch_layer_count_is_rejected(self):
        p = self.patch()
        with self.assertRaises(ValueError):
            LayeredSoilMosaicPatch(
                p.surface, (self.soil_layer(),), (SoilLayerState(20.0, 280.0),),
                5.0, 0.0, 2.0, 2.0,
            )


if __name__ == "__main__":
    unittest.main()
