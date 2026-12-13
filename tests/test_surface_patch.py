import unittest

from nca.atmospheric_transfer import estimate_neutral_vapour_transfer
from nca.condensate_fate import SurfaceLiquidWaterProperties, SurfaceLiquidWaterState
from nca.surface_energy import (
    SurfaceEnergyForcing, SurfaceThermalProperties, SurfaceThermalState,
    advance_surface_temperature,
)
from nca.surface_patch import SurfacePatchProperties, SurfacePatchState


class SurfacePatchTests(unittest.TestCase):
    def make_patch(self, *, albedo=0.2, heat_capacity=100000.0,
                   emissivity=0.95, sensible=10.0, retention=0.01,
                   momentum_roughness=0.1, scalar_roughness=0.01):
        return SurfacePatchProperties(
            thermal=SurfaceThermalProperties(
                albedo, emissivity, heat_capacity, sensible
            ),
            liquid_water=SurfaceLiquidWaterProperties(retention),
            momentum_roughness_length_m=momentum_roughness,
            scalar_roughness_length_m=scalar_roughness,
        )

    def test_patch_is_parameterized_without_material_category(self):
        patch = self.make_patch()
        self.assertFalse(hasattr(patch, "material_type"))
        self.assertEqual(patch.thermal.albedo, 0.2)
        self.assertEqual(patch.liquid_water.retention_capacity_kg_m2, 0.01)

    def test_albedo_changes_absorbed_solar_energy_and_temperature(self):
        forcing = SurfaceEnergyForcing(
            direct_shortwave_w_m2=500.0,
            diffuse_shortwave_w_m2=100.0,
            downwelling_longwave_w_m2=300.0,
            air_temperature_k=290.0,
        )
        state = SurfaceThermalState(290.0)
        dark = advance_surface_temperature(
            state, self.make_patch(albedo=0.1).thermal, forcing, 60.0
        )
        bright = advance_surface_temperature(
            state, self.make_patch(albedo=0.8).thermal, forcing, 60.0
        )
        self.assertGreater(dark.absorbed_shortwave_w_m2, bright.absorbed_shortwave_w_m2)
        self.assertGreater(dark.temperature_after_k, bright.temperature_after_k)

    def test_areal_heat_capacity_changes_temperature_response(self):
        forcing = SurfaceEnergyForcing(
            direct_shortwave_w_m2=500.0,
            diffuse_shortwave_w_m2=100.0,
            downwelling_longwave_w_m2=300.0,
            air_temperature_k=290.0,
        )
        state = SurfaceThermalState(290.0)
        low_capacity = advance_surface_temperature(
            state, self.make_patch(heat_capacity=50000.0).thermal, forcing, 60.0
        )
        high_capacity = advance_surface_temperature(
            state, self.make_patch(heat_capacity=200000.0).thermal, forcing, 60.0
        )
        self.assertGreater(
            abs(low_capacity.temperature_after_k - 290.0),
            abs(high_capacity.temperature_after_k - 290.0),
        )

    def test_patch_roughness_changes_aerodynamic_resistance(self):
        smooth = self.make_patch(
            momentum_roughness=0.001, scalar_roughness=0.0001
        )
        rough = self.make_patch(
            momentum_roughness=0.1, scalar_roughness=0.01
        )
        smooth_transfer = estimate_neutral_vapour_transfer(
            smooth.transfer_properties(
                wind_speed_m_s=2.0, measurement_height_m=2.0,
                air_temperature_k=290.0,
            )
        )
        rough_transfer = estimate_neutral_vapour_transfer(
            rough.transfer_properties(
                wind_speed_m_s=2.0, measurement_height_m=2.0,
                air_temperature_k=290.0,
            )
        )
        self.assertGreater(
            smooth_transfer.aerodynamic_resistance_s_m,
            rough_transfer.aerodynamic_resistance_s_m,
        )

    def test_surface_state_storage_must_fit_patch_capacity(self):
        patch = self.make_patch(retention=0.01)
        with self.assertRaises(ValueError):
            patch.validate_state(SurfacePatchState(
                SurfaceThermalState(290.0), SurfaceLiquidWaterState(0.02)
            ))

    def test_roughness_must_be_positive(self):
        with self.assertRaises(ValueError):
            self.make_patch(momentum_roughness=0.0)


if __name__ == "__main__":
    unittest.main()
