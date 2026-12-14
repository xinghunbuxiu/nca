import unittest

from nca.active_exploration import MotorCommand
from nca.embodied_world import Body, EmbodiedWorld, PhysicalObject


def run_initial_contact(*, contact_force: float, resistance: float = 2.0):
    world = EmbodiedWorld([
        PhysicalObject(
            object_id="hidden-object",
            position=(0.4, 0.0),
            radius=0.25,
            resistance=resistance,
            surface_response=0.5,
        )
    ])
    body = Body(position=(0.0, 0.0), radius=0.25)
    step = world.execute(
        body,
        MotorCommand(
            command_id=f"contact-{contact_force}",
            movement=(0.0, 0.0),
            contact=contact_force,
        ),
    )
    assert len(step.perceptions) == 1
    return world, body, step.perceptions[0]


class MechanicalContactBoundaryAudit115Tests(unittest.TestCase):
    def test_current_mechanical_strain_is_geometry_derived_not_force_derived(self):
        _, _, low_force = run_initial_contact(contact_force=0.0)
        _, _, high_force = run_initial_contact(contact_force=1.0)

        self.assertAlmostEqual(low_force.mechanical_strain, 0.4)
        self.assertAlmostEqual(high_force.mechanical_strain, 0.4)
        self.assertNotEqual(low_force.features, high_force.features)
        self.assertTrue(any(x.startswith("contact-response:") for x in low_force.features))
        self.assertTrue(any(x.startswith("contact-response:") for x in high_force.features))

    def test_resistance_changes_later_geometry_not_initial_proxy(self):
        high_resistance_world, high_body, high_resistance_initial = run_initial_contact(
            contact_force=1.0, resistance=0.9
        )
        low_resistance_world, low_body, low_resistance_initial = run_initial_contact(
            contact_force=1.0, resistance=0.1
        )
        self.assertAlmostEqual(
            high_resistance_initial.mechanical_strain,
            low_resistance_initial.mechanical_strain,
        )

        command = MotorCommand("hold", (0.0, 0.0), contact=0.0)
        high_next = high_resistance_world.execute(high_body, command).perceptions[0]
        low_next = low_resistance_world.execute(low_body, command).perceptions[0]
        self.assertGreater(
            high_next.mechanical_strain,
            low_next.mechanical_strain,
        )

    def test_world_identity_does_not_leak_through_audit_observation(self):
        _, _, perception = run_initial_contact(contact_force=0.5)
        self.assertFalse(hasattr(perception, "object_id"))
        self.assertFalse(any("hidden-object" in feature for feature in perception.features))


if __name__ == "__main__":
    unittest.main()
