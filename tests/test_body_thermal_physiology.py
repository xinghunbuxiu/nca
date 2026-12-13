import unittest

from nca.body_thermal_physiology import (
    BodyThermalProperties,
    BodyThermalState,
    advance_body_thermal_state,
)


class BodyThermalPhysiologyTests(unittest.TestCase):
    def setUp(self):
        self.properties = BodyThermalProperties(
            core_areal_heat_capacity_j_m2_k=200_000.0,
            skin_areal_heat_capacity_j_m2_k=20_000.0,
            core_skin_conductance_w_m2_k=5.0,
            skin_environment_conductance_w_m2_k=8.0,
        )

    def test_internal_heat_flows_from_warmer_core_to_skin(self):
        state = BodyThermalState(310.15, 305.15)
        step = advance_body_thermal_state(
            state, self.properties, ambient_temperature_k=295.15,
            metabolic_heat_w_m2=0.0, elapsed_seconds=10.0,
        )
        self.assertGreater(step.core_to_skin_heat_w_m2, 0.0)
        self.assertLess(step.state_after.core_temperature_k, state.core_temperature_k)
        self.assertGreater(step.state_after.skin_temperature_k, state.skin_temperature_k)

    def test_environment_can_heat_skin_when_it_is_warmer(self):
        state = BodyThermalState(310.15, 300.15)
        step = advance_body_thermal_state(
            state, self.properties, ambient_temperature_k=315.15,
            metabolic_heat_w_m2=0.0, elapsed_seconds=1.0,
        )
        self.assertLess(step.skin_to_environment_heat_w_m2, 0.0)
        self.assertGreater(step.state_after.skin_temperature_k, state.skin_temperature_k)

    def test_metabolic_heat_increases_core_energy(self):
        state = BodyThermalState(310.15, 305.15)
        step = advance_body_thermal_state(
            state, self.properties, ambient_temperature_k=305.15,
            metabolic_heat_w_m2=100.0, elapsed_seconds=1.0,
        )
        self.assertGreater(step.core_energy_change_j_m2, 0.0)

    def test_energy_conservation_internal_exchange_cancels(self):
        state = BodyThermalState(310.15, 305.15)
        step = advance_body_thermal_state(
            state, self.properties, ambient_temperature_k=295.15,
            metabolic_heat_w_m2=80.0, elapsed_seconds=5.0,
        )
        self.assertAlmostEqual(step.energy_balance_residual_j_m2, 0.0)
        total_storage = step.core_energy_change_j_m2 + step.skin_energy_change_j_m2
        expected = (80.0 - step.skin_to_environment_heat_w_m2) * 5.0
        self.assertAlmostEqual(total_storage, expected)

    def test_no_gradient_no_metabolism_means_no_change(self):
        state = BodyThermalState(300.0, 300.0)
        props = BodyThermalProperties(200_000.0, 20_000.0, 0.0, 0.0)
        step = advance_body_thermal_state(
            state, props, ambient_temperature_k=300.0,
            metabolic_heat_w_m2=0.0, elapsed_seconds=60.0,
        )
        self.assertEqual(step.state_after, state)

    def test_rejects_non_physical_inputs(self):
        with self.assertRaises(ValueError):
            BodyThermalProperties(0.0, 1.0, 1.0, 1.0)
        with self.assertRaises(ValueError):
            advance_body_thermal_state(
                BodyThermalState(300.0, 299.0), self.properties,
                ambient_temperature_k=300.0, metabolic_heat_w_m2=0.0,
                elapsed_seconds=0.0,
            )


if __name__ == "__main__":
    unittest.main()
