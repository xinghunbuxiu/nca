import unittest

from nca.hodgkin_huxley import (
    HodgkinHuxleyMembrane,
    HodgkinHuxleyParameters,
    gating_rates,
    squid_giant_axon_1952_parameters,
)


class HodgkinHuxleyMembraneTests(unittest.TestCase):
    def test_rate_functions_are_finite_at_removable_singularities(self):
        for voltage in (-40.0, -55.0):
            rates = gating_rates(voltage)
            for pair in rates.values():
                self.assertTrue(all(value > 0.0 for value in pair))
        self.assertAlmostEqual(gating_rates(-40.0)["m"][0], 1.0)
        self.assertAlmostEqual(gating_rates(-55.0)["n"][0], 0.1)

    def test_resting_gates_are_initialized_at_steady_state(self):
        model = HodgkinHuxleyMembrane(squid_giant_axon_1952_parameters())
        before = model.gates
        frame = model.step(0.0)
        self.assertAlmostEqual(frame.voltage_mv, -65.0, places=3)
        self.assertEqual(model.tick, 1)
        self.assertTrue(all(0.0 <= value <= 1.0 for value in before.values()))

    def test_sodium_activation_is_fast_and_inactivation_develops(self):
        model = HodgkinHuxleyMembrane(squid_giant_axon_1952_parameters())
        initial = model.gates
        frames = [model.step(10.0) for _ in range(20)]
        self.assertGreater(model.gates["m"], initial["m"])
        self.assertLess(model.gates["h"], initial["h"])
        self.assertTrue(all(frame.sodium_conductance_ms_per_cm2 >= 0 for frame in frames))

    def test_action_potential_emerges_from_ionic_dynamics(self):
        model = HodgkinHuxleyMembrane(squid_giant_axon_1952_parameters())
        voltages = []
        for tick in range(3000):
            current = 10.0 if 100 <= tick < 200 else 0.0
            voltages.append(model.step(current).voltage_mv)
        self.assertGreater(max(voltages), 0.0)
        self.assertLess(min(voltages), -60.0)
        self.assertGreater(max(voltages), 30.0)

    def test_ionic_currents_follow_conductance_and_reversal_potentials(self):
        model = HodgkinHuxleyMembrane(squid_giant_axon_1952_parameters())
        frame = model.step(0.0)
        self.assertAlmostEqual(
            frame.sodium_current_ua_per_cm2,
            frame.sodium_conductance_ms_per_cm2 * (-65.0 - 50.0),
        )
        self.assertAlmostEqual(
            frame.potassium_current_ua_per_cm2,
            frame.potassium_conductance_ms_per_cm2 * (-65.0 + 77.0),
        )
        self.assertAlmostEqual(
            frame.net_membrane_current_ua_per_cm2,
            -(frame.sodium_current_ua_per_cm2
              + frame.potassium_current_ua_per_cm2
              + frame.leak_current_ua_per_cm2),
        )

    def test_gate_state_is_bounded_and_reset_restores_initial_state(self):
        model = HodgkinHuxleyMembrane(squid_giant_axon_1952_parameters())
        initial_gates = model.gates
        for _ in range(100):
            model.step(15.0)
        self.assertTrue(all(0.0 <= value <= 1.0 for value in model.gates.values()))
        model.reset()
        self.assertEqual(model.tick, 0)
        self.assertEqual(model.voltage_mv, -65.0)
        self.assertEqual(model.gates, initial_gates)

    def test_parameter_validation(self):
        with self.assertRaises(ValueError):
            squid_giant_axon_1952_parameters(time_step_ms=0.1)
        with self.assertRaises(ValueError):
            HodgkinHuxleyParameters(0, 120, 36, 0.3, 50, -77, -54.387, -65, 0.01)
        with self.assertRaises(ValueError):
            gating_rates(float("nan"))


if __name__ == "__main__":
    unittest.main()
