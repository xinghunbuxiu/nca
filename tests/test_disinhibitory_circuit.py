import unittest

from nca.disinhibitory_circuit import (
    DisinhibitoryCircuit,
    DisinhibitoryCircuitParameters,
)


class DisinhibitoryCircuitTests(unittest.TestCase):
    def setUp(self):
        self.parameters = DisinhibitoryCircuitParameters(
            intermediate_baseline_activity=0.8,
            target_baseline_activity=0.7,
            upstream_to_intermediate_strength=0.75,
            intermediate_to_target_strength=0.5,
        )

    def test_increasing_upstream_inhibition_reduces_intermediate_activity(self):
        circuit = DisinhibitoryCircuit(self.parameters)
        low = circuit.step(0.2)
        high = circuit.step(0.8)
        self.assertLess(high.intermediate_activity, low.intermediate_activity)

    def test_reducing_intermediate_inhibition_disinhibits_target(self):
        circuit = DisinhibitoryCircuit(self.parameters)
        low = circuit.step(0.2)
        high = circuit.step(0.8)
        self.assertGreater(high.target_activity_proxy, low.target_activity_proxy)

    def test_zero_upstream_drive_leaves_intermediate_at_baseline(self):
        circuit = DisinhibitoryCircuit(self.parameters)
        frame = circuit.step(0.0)
        self.assertAlmostEqual(frame.intermediate_activity, 0.8)
        self.assertAlmostEqual(frame.intermediate_inhibitory_drive, 0.4)
        self.assertAlmostEqual(frame.target_activity_proxy, 0.42)

    def test_maximal_upstream_drive_suppresses_intermediate(self):
        circuit = DisinhibitoryCircuit(self.parameters)
        frame = circuit.step(1.0)
        self.assertAlmostEqual(frame.intermediate_activity, 0.2)
        self.assertAlmostEqual(frame.target_activity_proxy, 0.63)

    def test_zero_first_connection_prevents_disinhibition(self):
        parameters = DisinhibitoryCircuitParameters(0.8, 0.7, 0.0, 0.5)
        circuit = DisinhibitoryCircuit(parameters)
        a = circuit.step(0.0)
        b = circuit.step(1.0)
        self.assertAlmostEqual(a.intermediate_activity, b.intermediate_activity)
        self.assertAlmostEqual(a.target_activity_proxy, b.target_activity_proxy)

    def test_zero_second_connection_decouples_target(self):
        parameters = DisinhibitoryCircuitParameters(0.8, 0.7, 0.75, 0.0)
        circuit = DisinhibitoryCircuit(parameters)
        a = circuit.step(0.0)
        b = circuit.step(1.0)
        self.assertAlmostEqual(a.target_activity_proxy, b.target_activity_proxy)

    def test_parameters_and_inputs_are_validated(self):
        with self.assertRaises(ValueError):
            DisinhibitoryCircuitParameters(1.1, 0.7, 0.5, 0.5)
        with self.assertRaises(ValueError):
            DisinhibitoryCircuitParameters(0.5, 0.7, -0.1, 0.5)
        circuit = DisinhibitoryCircuit(self.parameters)
        for invalid in (-0.1, 1.1, float("nan")):
            with self.assertRaises(ValueError):
                circuit.step(invalid)

    def test_reset(self):
        circuit = DisinhibitoryCircuit(self.parameters)
        circuit.step(0.5)
        circuit.reset()
        self.assertEqual(circuit.tick, 0)
        self.assertEqual(circuit.step(0.0).tick, 0)


if __name__ == "__main__":
    unittest.main()
