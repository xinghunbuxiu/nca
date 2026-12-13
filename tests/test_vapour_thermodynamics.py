import unittest

from nca.local_air import AirColumnProperties
from nca.vapour_thermodynamics import (
    AirMoistureState,
    diagnose_air_moisture,
    equilibrate_condensation,
    saturation_vapour_pressure_pa,
)


class VapourThermodynamicsTests(unittest.TestCase):
    def setUp(self):
        self.air = AirColumnProperties(1.2, 10.0, 1005.0)

    def test_buck_saturation_pressure_reference_points(self):
        self.assertAlmostEqual(saturation_vapour_pressure_pa(273.15), 611.21, delta=1.0)
        self.assertAlmostEqual(saturation_vapour_pressure_pa(293.15), 2338.0, delta=10.0)

    def test_unsaturated_air_does_not_condense(self):
        state = AirMoistureState(293.15, 0.005)
        result = equilibrate_condensation(state, self.air)
        self.assertEqual(result.condensed_kg_m2, 0.0)
        self.assertEqual(result.state_after, state)

    def test_exact_saturation_does_not_condense(self):
        temperature = 293.15
        vapour_mass = (
            saturation_vapour_pressure_pa(temperature) * self.air.depth_m
            / (461.5 * temperature)
        )
        result = equilibrate_condensation(
            AirMoistureState(temperature, vapour_mass), self.air
        )
        self.assertAlmostEqual(result.diagnostics_before.relative_humidity, 1.0)
        self.assertEqual(result.condensed_kg_m2, 0.0)

    def test_supersaturated_air_condenses_to_saturation(self):
        state = AirMoistureState(293.15, 0.03)
        result = equilibrate_condensation(state, self.air)
        self.assertGreater(result.condensed_kg_m2, 0.0)
        self.assertAlmostEqual(result.diagnostics_after.relative_humidity, 1.0, places=8)
        self.assertGreater(result.state_after.temperature_k, state.temperature_k)

    def test_water_mass_is_conserved_and_liquid_store_increases(self):
        state = AirMoistureState(293.15, 0.03, 0.001)
        result = equilibrate_condensation(state, self.air)
        self.assertAlmostEqual(
            state.water_vapour_kg_m2 + state.liquid_condensate_kg_m2,
            result.state_after.water_vapour_kg_m2 + result.state_after.liquid_condensate_kg_m2,
            places=12,
        )
        self.assertAlmostEqual(result.water_mass_balance_residual_kg_m2, 0.0, places=12)
        self.assertAlmostEqual(
            result.state_after.liquid_condensate_kg_m2,
            state.liquid_condensate_kg_m2 + result.condensed_kg_m2,
        )

    def test_condensation_latent_heat_warms_air_conservatively(self):
        result = equilibrate_condensation(AirMoistureState(293.15, 0.03), self.air)
        self.assertGreater(result.latent_heat_released_j_m2, 0.0)
        self.assertAlmostEqual(result.energy_balance_residual_j_m2, 0.0, places=7)

    def test_warming_changes_saturation_capacity_and_pressure(self):
        result = equilibrate_condensation(AirMoistureState(293.15, 0.03), self.air)
        self.assertGreater(
            saturation_vapour_pressure_pa(result.state_after.temperature_k),
            saturation_vapour_pressure_pa(293.15),
        )
        self.assertLess(result.state_after.water_vapour_kg_m2, 0.03)

    def test_invalid_inputs_and_out_of_range_temperature_are_rejected(self):
        with self.assertRaises(ValueError):
            saturation_vapour_pressure_pa(260.0)
        with self.assertRaises(ValueError):
            equilibrate_condensation(AirMoistureState(293.15, 0.03), self.air, latent_heat_vaporization_j_kg=0.0)
        with self.assertRaises(ValueError):
            AirMoistureState(293.15, -0.1)


if __name__ == "__main__":
    unittest.main()
