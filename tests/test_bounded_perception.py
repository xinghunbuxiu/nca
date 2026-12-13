import unittest

from nca.active_exploration import MotorCommand
from nca.embodied_world import Body, EmbodiedWorld, PhysicalObject


class BoundedPerceptionTests(unittest.TestCase):
    def test_attention_capacity_hides_farther_objects_from_the_individual(self):
        world = EmbodiedWorld(
            (
                PhysicalObject("near-private", (1.0, 0.0), 0.2, 0.2, 0.5),
                PhysicalObject("far-private", (2.0, 0.0), 0.2, 0.2, 0.9),
            ),
            vision_range=5.0,
            max_perceptions_per_frame=1,
        )

        result = world.execute(Body(), MotorCommand("still", (0.0, 0.0)))

        self.assertEqual(len(result.perceptions), 1)
        self.assertEqual(result.perceptions[0].position, (1.0, 0.0))
        self.assertFalse(any(
            "visual:4" in perception.features
            for perception in result.perceptions
        ))
        self.assertFalse(hasattr(result.perceptions[0], "object_id"))

    def test_perceived_position_can_be_coarser_than_world_position(self):
        world = EmbodiedWorld(
            (PhysicalObject("private", (1.13, 0.17), 0.2, 0.2, 0.5),),
            position_resolution=0.5,
        )

        result = world.execute(Body(), MotorCommand("still", (0.0, 0.0)))

        self.assertEqual(result.perceptions[0].position, (1.0, 0.0))

    def test_default_sensor_configuration_preserves_existing_full_frame(self):
        world = EmbodiedWorld(
            (
                PhysicalObject("a", (1.0, 0.0), 0.2, 0.2, 0.5),
                PhysicalObject("b", (2.0, 0.0), 0.2, 0.2, 0.5),
            )
        )

        result = world.execute(Body(), MotorCommand("still", (0.0, 0.0)))

        self.assertEqual(len(result.perceptions), 2)

    def test_invalid_attention_capacity_is_rejected(self):
        item = PhysicalObject("a", (1.0, 0.0), 0.2, 0.2, 0.5)
        with self.assertRaises(ValueError):
            EmbodiedWorld((item,), max_perceptions_per_frame=0)


if __name__ == "__main__":
    unittest.main()
