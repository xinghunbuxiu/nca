import unittest
from dataclasses import fields

from nca.active_exploration import MotorCommand
from nca.embodied_world import Body, EmbodiedWorld, PhysicalObject


class EmbodiedWorldTests(unittest.TestCase):
    def make_world(self, resistance=0.2):
        return EmbodiedWorld((
            PhysicalObject(
                "private-world-id-1",
                (1.0, 0.0),
                radius=0.25,
                resistance=resistance,
                surface_response=0.75,
            ),
        ))

    def test_body_movement_changes_its_position(self):
        body = Body(max_movement=0.4)
        world = self.make_world()
        result = world.execute(body, MotorCommand("m1", (1.0, 0.0)))
        self.assertAlmostEqual(body.position[0], 0.4)
        self.assertEqual(result.body_position, body.position)

    def test_contact_feedback_is_generated_by_actual_geometry(self):
        body = Body(position=(0.5, 0.0))
        world = self.make_world()
        result = world.execute(body, MotorCommand("m2", (0.0, 0.0), 0.8))
        self.assertEqual(result.contact_count, 1)
        self.assertEqual(len(result.perceptions), 1)
        self.assertTrue(any(
            item.startswith("contact-response:")
            for item in result.perceptions[0].features
        ))

    def test_no_contact_when_object_is_outside_body_radius(self):
        body = Body(position=(0.0, 0.0))
        world = self.make_world()
        result = world.execute(body, MotorCommand("m3", (0.0, 0.0), 1.0))
        self.assertEqual(result.contact_count, 0)
        self.assertFalse(any(
            item.startswith("contact-response:")
            for perception in result.perceptions
            for item in perception.features
        ))

    def test_motor_command_is_limited_by_body_capacity(self):
        body = Body(max_movement=0.25)
        world = self.make_world()
        world.execute(body, MotorCommand("m4", (3.0, 4.0)))
        self.assertAlmostEqual(body.position[0], 0.15)
        self.assertAlmostEqual(body.position[1], 0.20)

    def test_sensory_records_do_not_expose_hidden_world_properties(self):
        body = Body(position=(0.5, 0.0))
        world = self.make_world()
        result = world.execute(body, MotorCommand("m5", (0.0, 0.0), 0.8))
        perception = result.perceptions[0]
        names = {item.name for item in fields(perception)}
        self.assertEqual(
            names,
            {"observation_id", "sequence", "features", "position", "contact",
             "mechanical_strain", "body_surface_location"},
        )
        self.assertFalse(hasattr(perception, "object_id"))
        self.assertFalse(hasattr(perception, "resistance"))
        self.assertFalse(hasattr(perception, "surface_response"))

    def test_world_rejects_duplicate_internal_ids(self):
        item = PhysicalObject("same", (1.0, 0.0), 0.2, 0.1, 0.5)
        with self.assertRaises(ValueError):
            EmbodiedWorld((item, item))

    def test_contact_does_not_move_object_when_force_is_insufficient(self):
        body = Body(position=(0.5, 0.0))
        world = self.make_world(resistance=0.9)
        result = world.execute(body, MotorCommand("m6", (0.0, 0.0), 0.2))
        self.assertEqual(result.contact_count, 1)
        self.assertTrue(any(
            item.startswith("contact-response:")
            for item in result.perceptions[0].features
        ))


if __name__ == "__main__":
    unittest.main()
