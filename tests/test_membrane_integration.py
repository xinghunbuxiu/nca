import unittest

from nca.membrane_integration import (
    MembraneParameters,
    PassiveConductanceMembrane,
)


class PassiveConductanceMembraneTests(unittest.TestCase):
    def setUp(self):
        self.parameters = MembraneParameters(
            capacitance_uf_per_cm2=1.0,
            leak_conductance_ms_per_cm2=0.1,
            leak_reversal_mv=-65.0,
            excitatory_reversal_mv=0.0,
            inhibitory_reversal_mv=-80.0,
            initial_voltage_mv=-65.0,
            time_step_ms=0.1,
            spike_threshold_mv=-50.0,
        )

    def test_excitatory_conductance_depolarizes_membrane(self):
        frame = PassiveConductanceMembrane(self.parameters).step(0.2, 0.0)
        self.assertGreater(frame.voltage_mv, -65.0)
        self.assertGreater(frame.excitatory_current_ua_per_cm2, 0.0)

    def test_inhibitory_conductance_with_negative_reversal_hyperpolarizes(self):
        frame = PassiveConductanceMembrane(self.parameters).step(0.0, 0.2)
        self.assertLess(frame.voltage_mv, -65.0)
        self.assertLess(frame.inhibitory_current_ua_per_cm2, 0.0)

    def test_inhibition_shunts_excitatory_depolarization(self):
        no_inhibition = PassiveConductanceMembrane(self.parameters).step(0.2, 0.0)
        with_inhibition = PassiveConductanceMembrane(self.parameters).step(0.2, 0.2)
        self.assertGreater(no_inhibition.voltage_mv, -65.0)
        self.assertGreater(with_inhibition.voltage_mv, -65.0)
        self.assertLess(with_inhibition.voltage_mv, no_inhibition.voltage_mv)

    def test_inhibitory_reversal_near_rest_shunts_without_hyperpolarizing(self):
        parameters = MembraneParameters(
            1.0, 0.1, -65.0, 0.0, -65.0, -65.0, 0.1, -50.0
        )
        no_inhibition_membrane = PassiveConductanceMembrane(parameters)
        with_inhibition_membrane = PassiveConductanceMembrane(parameters)
        no_inhibition_membrane.step(0.2, 0.0)
        with_inhibition_membrane.step(0.2, 0.0)
        no_inhibition = no_inhibition_membrane.step(0.2, 0.0)
        with_inhibition = with_inhibition_membrane.step(0.2, 0.2)
        self.assertGreater(with_inhibition.voltage_mv, -65.0)
        self.assertLess(with_inhibition.voltage_mv, no_inhibition.voltage_mv)
        self.assertLess(with_inhibition.inhibitory_current_ua_per_cm2, 0.0)

    def test_voltage_accumulates_over_repeated_synaptic_input(self):
        membrane = PassiveConductanceMembrane(self.parameters)
        first = membrane.step(0.2, 0.0)
        second = membrane.step(0.2, 0.0)
        self.assertGreater(second.voltage_mv, first.voltage_mv)

    def test_currents_follow_conductance_reversal_equation(self):
        frame = PassiveConductanceMembrane(self.parameters).step(0.2, 0.1)
        self.assertAlmostEqual(frame.excitatory_current_ua_per_cm2, 0.2 * 65.0)
        self.assertAlmostEqual(frame.inhibitory_current_ua_per_cm2, 0.1 * -15.0)
        self.assertAlmostEqual(
            frame.net_current_ua_per_cm2,
            frame.leak_current_ua_per_cm2
            + frame.excitatory_current_ua_per_cm2
            + frame.inhibitory_current_ua_per_cm2,
        )

    def test_threshold_is_reported_but_spikes_are_not_generated(self):
        frame = PassiveConductanceMembrane(self.parameters).step(0.2, 0.0)
        self.assertAlmostEqual(
            frame.threshold_margin_mv,
            self.parameters.spike_threshold_mv - frame.voltage_mv,
        )
        self.assertLess(frame.voltage_mv, self.parameters.spike_threshold_mv)

    def test_rejects_negative_conductance_and_unstable_step(self):
        membrane = PassiveConductanceMembrane(self.parameters)
        with self.assertRaises(ValueError):
            membrane.step(-0.1, 0.0)
        with self.assertRaises(ValueError):
            membrane.step(0.0, float("nan"))
        unstable = MembraneParameters(1.0, 0.1, -65.0, 0.0, -80.0, -65.0, 1.0, -50.0)
        with self.assertRaises(ValueError):
            PassiveConductanceMembrane(unstable).step(1.0, 0.0)

    def test_parameters_validation_and_reset(self):
        with self.assertRaises(ValueError):
            MembraneParameters(0.0, 0.1, -65, 0, -80, -65, 0.1, -50)
        membrane = PassiveConductanceMembrane(self.parameters)
        membrane.step(0.2, 0.0)
        membrane.reset()
        self.assertEqual(membrane.tick, 0)
        self.assertEqual(membrane.voltage_mv, -65.0)
        self.assertEqual(membrane.step(0.0, 0.0).tick, 0)


if __name__ == "__main__":
    unittest.main()
