import unittest

from nca.disinhibitory_circuit import (
    DisinhibitoryCircuit,
    DisinhibitoryCircuitParameters,
)
from nca.presynaptic_thermal_modulation import (
    PresynapticTerminalParameters,
    PresynapticThermalModulator,
)


class PresynapticThermalModulationTests(unittest.TestCase):
    def setUp(self):
        self.terminals = (
            PresynapticTerminalParameters(
                "warm_sensitive", 310.0, 0.4, 0.08, 0.5, 0.8
            ),
            PresynapticTerminalParameters(
                "warm_suppressed", 310.0, 0.6, -0.05, 0.5, 0.8
            ),
            PresynapticTerminalParameters(
                "temperature_insensitive", 310.0, 0.3, 0.0, 0.5, 0.8
            ),
        )

    def test_temperature_changes_terminal_calcium_proxy(self):
        modulator = PresynapticThermalModulator((self.terminals[0],))
        baseline = modulator.step(310.0).terminals[0]
        warmer = modulator.step(311.0).terminals[0]
        self.assertAlmostEqual(baseline.calcium_proxy, 0.4)
        self.assertAlmostEqual(warmer.calcium_proxy, 0.48)
        self.assertGreater(warmer.inhibitory_release_proxy, baseline.inhibitory_release_proxy)

    def test_terminal_responses_are_heterogeneous_and_not_averaged(self):
        modulator = PresynapticThermalModulator(self.terminals)
        frame = modulator.step(311.0)
        by_id = {state.terminal_id: state for state in frame.terminals}
        self.assertGreater(by_id["warm_sensitive"].calcium_proxy, 0.4)
        self.assertLess(by_id["warm_suppressed"].calcium_proxy, 0.6)
        self.assertAlmostEqual(by_id["temperature_insensitive"].calcium_proxy, 0.3)

    def test_release_proxy_tracks_calcium_change(self):
        modulator = PresynapticThermalModulator((self.terminals[0],))
        baseline = modulator.step(310.0).terminals[0]
        warmer = modulator.step(311.0).terminals[0]
        self.assertAlmostEqual(
            warmer.inhibitory_release_proxy - baseline.inhibitory_release_proxy,
            0.8 * (warmer.calcium_proxy - baseline.calcium_proxy),
        )

    def test_release_proxy_modulates_existing_a_to_b_inhibitory_drive(self):
        modulator = PresynapticThermalModulator((self.terminals[0],))
        circuit = DisinhibitoryCircuit(DisinhibitoryCircuitParameters(
            0.8, 0.7, 1.0, 0.5
        ))
        baseline_terminal = modulator.step(310.0).terminals[0]
        warm_terminal = modulator.step(311.0).terminals[0]
        baseline_frame = circuit.step(baseline_terminal.inhibitory_release_proxy)
        warm_frame = circuit.step(warm_terminal.inhibitory_release_proxy)
        self.assertGreater(warm_frame.upstream_inhibitory_drive,
                           baseline_frame.upstream_inhibitory_drive)
        self.assertLess(warm_frame.intermediate_activity,
                        baseline_frame.intermediate_activity)
        self.assertGreater(warm_frame.target_activity_proxy,
                           baseline_frame.target_activity_proxy)

    def test_zero_calcium_to_release_gain_disconnects_release_mapping(self):
        parameters = PresynapticTerminalParameters(
            "disconnected", 310.0, 0.4, 0.1, 0.5, 0.0
        )
        modulator = PresynapticThermalModulator((parameters,))
        a = modulator.step(309.0).terminals[0]
        b = modulator.step(311.0).terminals[0]
        self.assertNotEqual(a.calcium_proxy, b.calcium_proxy)
        self.assertAlmostEqual(a.inhibitory_release_proxy, b.inhibitory_release_proxy)

    def test_proxy_values_are_clamped_to_unit_interval(self):
        parameters = PresynapticTerminalParameters(
            "saturated", 310.0, 0.9, 2.0, 0.9, 2.0
        )
        state = PresynapticThermalModulator((parameters,)).step(311.0).terminals[0]
        self.assertEqual(state.calcium_proxy, 1.0)
        self.assertEqual(state.inhibitory_release_proxy, 1.0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            PresynapticTerminalParameters("bad", 0.0, 0.5, 0.1, 0.5, 1.0)
        with self.assertRaises(ValueError):
            PresynapticTerminalParameters("bad", 310.0, 1.1, 0.1, 0.5, 1.0)
        with self.assertRaises(ValueError):
            PresynapticTerminalParameters("bad", 310.0, 0.5, float("nan"), 0.5, 1.0)
        with self.assertRaises(ValueError):
            PresynapticTerminalParameters("bad", 310.0, 0.5, 0.1, 0.5, -1.0)
        with self.assertRaises(ValueError):
            PresynapticThermalModulator((self.terminals[0], self.terminals[0]))
        modulator = PresynapticThermalModulator((self.terminals[0],))
        for invalid in (0.0, -1.0, float("nan")):
            with self.assertRaises(ValueError):
                modulator.step(invalid)

    def test_reset(self):
        modulator = PresynapticThermalModulator((self.terminals[0],))
        modulator.step(310.0)
        modulator.reset()
        self.assertEqual(modulator.tick, 0)
        self.assertEqual(modulator.step(310.0).tick, 0)


if __name__ == "__main__":
    unittest.main()
