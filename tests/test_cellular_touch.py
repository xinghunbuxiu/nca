import unittest

from nca.active_exploration import MotorCommand
from nca.cellular_touch import CellularTouchSensor
from nca.embodied_world import Body, EmbodiedWorld, PhysicalObject


class CellularTouchIntegrationTests(unittest.TestCase):
    def test_geometric_overlap_creates_local_deformation(self):
        world = EmbodiedWorld((
            PhysicalObject("hidden-object", (0.3, 0.0), 0.2, 0.1, 0.5),
        ))
        step = world.execute(Body(), MotorCommand("still", (0.0, 0.0)))
        self.assertEqual(len(step.perceptions), 1)
        touch = step.perceptions[0]
        self.assertTrue(touch.contact)
        self.assertGreater(touch.mechanical_strain, 0.0)
        self.assertEqual(touch.body_surface_location, (-1.0, 0.0))

    def test_different_contact_locations_activate_different_receptors(self):
        world = EmbodiedWorld((
            PhysicalObject("left", (-0.3, 0.0), 0.2, 0.1, 0.5),
            PhysicalObject("right", (0.3, 0.0), 0.2, 0.1, 0.5),
        ))
        step = world.execute(Body(), MotorCommand("still", (0.0, 0.0)))
        result = CellularTouchSensor(sectors=8).read(step.perceptions)
        self.assertEqual(
            {response.cell_id for response in result.receptor_responses},
            {"surface-cell-0", "surface-cell-4"},
        )

    def test_signal_propagates_only_to_neighboring_surface_cells(self):
        world = EmbodiedWorld((
            PhysicalObject("right", (0.3, 0.0), 0.2, 0.1, 0.5),
        ))
        step = world.execute(Body(), MotorCommand("still", (0.0, 0.0)))
        result = CellularTouchSensor(sectors=8, transmission=0.25).read(step.perceptions)
        self.assertEqual(len(result.receptor_responses), 1)
        self.assertEqual(
            {signal.target_cell for signal in result.propagated_signals},
            {"surface-cell-1", "surface-cell-7"},
        )
        self.assertTrue(all(signal.amplitude < result.receptor_responses[0].receptor_signal
                            for signal in result.propagated_signals))

    def test_no_contact_produces_no_cellular_signal(self):
        world = EmbodiedWorld((
            PhysicalObject("distant", (2.0, 0.0), 0.2, 0.1, 0.5),
        ))
        step = world.execute(Body(), MotorCommand("still", (0.0, 0.0)))
        result = CellularTouchSensor().read(step.perceptions)
        self.assertEqual(result.receptor_responses, ())
        self.assertEqual(result.propagated_signals, ())


if __name__ == "__main__":
    unittest.main()
