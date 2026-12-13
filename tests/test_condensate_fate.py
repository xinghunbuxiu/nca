import unittest

from nca.condensate_fate import (
    CondensateSettlingProperties,
    SurfaceLiquidWaterProperties,
    SurfaceLiquidWaterState,
    advance_condensate_fate,
    stokes_terminal_settling_velocity_m_s,
)
from nca.vapour_thermodynamics import AirMoistureState


class CondensateFateTests(unittest.TestCase):
    def settling(self, **changes):
        values = dict(
            droplet_radius_m=10e-6,
            liquid_water_density_kg_m3=1000.0,
            air_dynamic_viscosity_pa_s=1.81e-5,
            air_density_kg_m3=1.2,
            column_depth_m=10.0,
        )
        values.update(changes)
        return CondensateSettlingProperties(**values)

    def advance(self, **changes):
        values = dict(
            air_state=AirMoistureState(293.15, 0.008, 0.02),
            surface_state=SurfaceLiquidWaterState(0.0),
            settling_properties=self.settling(),
            surface_properties=SurfaceLiquidWaterProperties(0.01),
            surface_temperature_k=293.15,
            vapour_transfer_coefficient_kg_m2_s_pa=0.0,
            step_seconds=60.0,
        )
        values.update(changes)
        return advance_condensate_fate(**values)

    def test_stokes_velocity_and_reynolds_are_positive_and_valid(self):
        velocity, reynolds = stokes_terminal_settling_velocity_m_s(self.settling())
        self.assertGreater(velocity, 0.0)
        self.assertGreater(reynolds, 0.0)
        self.assertLessEqual(reynolds, 0.1)

    def test_airborne_condensate_deposits_over_time(self):
        short = self.advance(step_seconds=60.0)
        long = self.advance(step_seconds=600.0)
        self.assertGreater(short.deposited_kg_m2, 0.0)
        self.assertGreater(long.deposited_kg_m2, short.deposited_kg_m2)
        self.assertAlmostEqual(
            short.air_state_after.liquid_condensate_kg_m2
            + short.deposited_kg_m2,
            0.02,
        )

    def test_zero_condensate_produces_no_deposition(self):
        result = self.advance(
            air_state=AirMoistureState(293.15, 0.008, 0.0)
        )
        self.assertEqual(result.deposited_kg_m2, 0.0)

    def test_surface_retention_capacity_overflow_is_runoff(self):
        result = self.advance(
            air_state=AirMoistureState(293.15, 0.008, 0.2),
            surface_properties=SurfaceLiquidWaterProperties(0.001),
            step_seconds=3600.0,
        )
        self.assertGreater(result.runoff_kg_m2, 0.0)
        self.assertLessEqual(result.surface_state_after.storage_kg_m2, 0.001 + 1e-12)

    def test_surface_water_evaporates_back_to_air_when_pressure_gradient_allows(self):
        result = self.advance(
            surface_state=SurfaceLiquidWaterState(0.005),
            surface_properties=SurfaceLiquidWaterProperties(0.01),
            vapour_transfer_coefficient_kg_m2_s_pa=1e-8,
            step_seconds=60.0,
        )
        self.assertGreater(result.evaporated_kg_m2, 0.0)
        self.assertAlmostEqual(
            result.air_state_after.water_vapour_kg_m2,
            0.008 + result.evaporated_kg_m2,
        )
        self.assertAlmostEqual(
            result.surface_state_after.storage_kg_m2 + result.evaporated_kg_m2,
            0.005 + result.deposited_kg_m2,
        )

    def test_no_evaporation_against_saturated_or_higher_air_pressure(self):
        result = self.advance(
            air_state=AirMoistureState(293.15, 0.2, 0.0),
            surface_state=SurfaceLiquidWaterState(0.005),
            vapour_transfer_coefficient_kg_m2_s_pa=1e-8,
        )
        self.assertEqual(result.evaporated_kg_m2, 0.0)

    def test_water_mass_is_conserved_across_all_stores_and_fluxes(self):
        result = self.advance(
            air_state=AirMoistureState(293.15, 0.008, 0.2),
            surface_state=SurfaceLiquidWaterState(0.003),
            surface_properties=SurfaceLiquidWaterProperties(0.01),
            vapour_transfer_coefficient_kg_m2_s_pa=1e-8,
            step_seconds=3600.0,
        )
        self.assertAlmostEqual(result.water_balance_residual_kg_m2, 0.0, places=12)

    def test_stokes_model_rejects_out_of_range_droplet(self):
        with self.assertRaises(ValueError):
            stokes_terminal_settling_velocity_m_s(
                self.settling(droplet_radius_m=100e-6)
            )

    def test_invalid_capacity_and_transfer_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            SurfaceLiquidWaterProperties(-1.0)
        with self.assertRaises(ValueError):
            self.advance(vapour_transfer_coefficient_kg_m2_s_pa=-1.0)
        with self.assertRaises(ValueError):
            self.advance(step_seconds=0.0)


if __name__ == "__main__":
    unittest.main()
