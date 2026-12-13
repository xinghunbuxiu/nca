import unittest

from nca.condensate_fate import SurfaceLiquidWaterProperties, SurfaceLiquidWaterState
from nca.surface_energy import (
    SurfaceEnergyForcing, SurfaceThermalProperties, SurfaceThermalState,
    advance_surface_temperature,
)
from nca.surface_mosaic import (
    SurfacePatchElement, SurfacePatchForcing, advance_surface_mosaic,
)
from nca.surface_patch import SurfacePatchProperties, SurfacePatchState


class SurfaceMosaicTests(unittest.TestCase):
    def patch(self, patch_id, fraction, *, albedo, capacity, temperature=290.0):
        properties = SurfacePatchProperties(
            thermal=SurfaceThermalProperties(albedo, 0.95, capacity, 10.0),
            liquid_water=SurfaceLiquidWaterProperties(0.02),
            momentum_roughness_length_m=0.1,
            scalar_roughness_length_m=0.01,
        )
        state = SurfacePatchState(
            SurfaceThermalState(temperature), SurfaceLiquidWaterState(0.0)
        )
        return SurfacePatchElement(patch_id, fraction, properties, state)

    def forcing(self, patch_id):
        return SurfacePatchForcing(
            patch_id,
            SurfaceEnergyForcing(
                direct_shortwave_w_m2=500.0,
                diffuse_shortwave_w_m2=100.0,
                downwelling_longwave_w_m2=300.0,
                air_temperature_k=290.0,
            ),
        )

    def test_distinct_patches_keep_distinct_temperature_states(self):
        patches = (
            self.patch("west", 0.4, albedo=0.1, capacity=50000.0),
            self.patch("east", 0.6, albedo=0.8, capacity=200000.0),
        )
        result = advance_surface_mosaic(
            patches, (self.forcing("west"), self.forcing("east")), 60.0
        )
        west, east = result.patches_after
        self.assertNotEqual(
            west.state.thermal.temperature_k, east.state.thermal.temperature_k
        )
        self.assertEqual(west.state.liquid_water.storage_kg_m2, 0.0)
        self.assertEqual(east.state.liquid_water.storage_kg_m2, 0.0)

    def test_area_weighted_absorption_is_sum_of_patch_fluxes(self):
        patches = (
            self.patch("a", 0.25, albedo=0.0, capacity=100000.0),
            self.patch("b", 0.75, albedo=0.8, capacity=100000.0),
        )
        result = advance_surface_mosaic(
            patches, (self.forcing("a"), self.forcing("b")), 30.0
        )
        expected = 0.25 * 600.0 + 0.75 * 120.0
        self.assertAlmostEqual(
            result.area_weighted_absorbed_shortwave_w_m2, expected
        )

    def test_one_patch_mosaic_matches_single_patch_energy_step(self):
        patch = self.patch("only", 1.0, albedo=0.3, capacity=100000.0)
        forcing = self.forcing("only").forcing
        expected = advance_surface_temperature(
            patch.state.thermal, patch.properties.thermal, forcing, 30.0
        )
        result = advance_surface_mosaic((patch,), (self.forcing("only"),), 30.0)
        self.assertAlmostEqual(
            result.patches_after[0].state.thermal.temperature_k,
            expected.temperature_after_k,
        )
        self.assertAlmostEqual(
            result.area_weighted_net_energy_flux_w_m2,
            expected.net_energy_flux_w_m2,
        )

    def test_patch_area_fractions_must_sum_to_one(self):
        patches = (
            self.patch("a", 0.4, albedo=0.2, capacity=100000.0),
            self.patch("b", 0.4, albedo=0.4, capacity=100000.0),
        )
        with self.assertRaises(ValueError):
            advance_surface_mosaic(
                patches, (self.forcing("a"), self.forcing("b")), 30.0
            )

    def test_patch_and_forcing_ids_must_match(self):
        patch = self.patch("a", 1.0, albedo=0.2, capacity=100000.0)
        with self.assertRaises(ValueError):
            advance_surface_mosaic((patch,), (self.forcing("b"),), 30.0)

    def test_duplicate_patch_ids_are_rejected(self):
        patches = (
            self.patch("same", 0.5, albedo=0.2, capacity=100000.0),
            self.patch("same", 0.5, albedo=0.8, capacity=100000.0),
        )
        with self.assertRaises(ValueError):
            advance_surface_mosaic(
                patches, (self.forcing("same"),), 30.0
            )


if __name__ == "__main__":
    unittest.main()
