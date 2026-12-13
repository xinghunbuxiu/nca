import unittest

from nca.cellular_sensation import (
    CellSignalNetwork, MechanicalStimulus, MechanosensitiveCell,
)


class CellularSensationTests(unittest.TestCase):
    def test_below_threshold_produces_no_receptor_signal(self):
        cell = MechanosensitiveCell("skin-1", threshold=0.2, gain=2.0)
        response = cell.transduce(MechanicalStimulus(0.1, 10))
        self.assertEqual(response.channel_activation, 0.0)
        self.assertEqual(response.receptor_signal, 0.0)

    def test_mechanical_deformation_is_transduced_at_receptor(self):
        cell = MechanosensitiveCell("skin-1", threshold=0.2, gain=2.0)
        response = cell.transduce(MechanicalStimulus(0.4, 10))
        self.assertAlmostEqual(response.channel_activation, 0.4)
        self.assertAlmostEqual(response.receptor_signal, 0.4)

    def test_receptor_signal_propagates_only_to_connected_neighbors(self):
        cell = MechanosensitiveCell("skin-1", threshold=0.0, gain=1.0)
        response = cell.transduce(MechanicalStimulus(0.8, 1))
        network = CellSignalNetwork((("skin-1", "nerve-1", 0.5),
                                     ("nerve-1", "nerve-2", 0.4)))
        first_hop = network.propagate(response)
        self.assertEqual(len(first_hop), 1)
        self.assertEqual(first_hop[0].target_cell, "nerve-1")
        self.assertAlmostEqual(first_hop[0].amplitude, 0.4)
        self.assertEqual(first_hop[0].path, ("skin-1", "nerve-1"))

    def test_invalid_transmission_is_rejected(self):
        with self.assertRaises(ValueError):
            CellSignalNetwork((("a", "b", 1.1),))


if __name__ == "__main__":
    unittest.main()
