import unittest

from nca.active_exploration import MotorCommand
from nca.embodied_regulation import HomeostaticRegulator
from nca.embodied_regulation_experiment import (
    EmbodiedRegulationExperiment,
    PerceivedContactFeedback,
)
from nca.embodied_world import Body, EmbodiedWorld, PhysicalObject


class EmbodiedRegulationIntegrationTests(unittest.TestCase):
    def test_feedback_adapter_reads_only_delivered_tactile_perceptions(self):
        from nca.embodied_world import PerceivedObject

        perceptions = (
            PerceivedObject("p1", 1, ("touch",), (0.0, 0.0), True),
            PerceivedObject("p2", 1, ("sight",), (1.0, 0.0), False),
        )
        self.assertEqual(PerceivedContactFeedback.read(perceptions), (1.0,))

    def test_action_runs_through_world_and_updates_personal_experience(self):
        world = EmbodiedWorld((
            PhysicalObject("private-object", (0.3, 0.0), 0.2, 0.1, 0.5),
        ))
        body = Body(max_movement=0.2, max_contact=1.0)
        regulator = HomeostaticRegulator((0.0,), (0.0,), seed=7)
        commands = (
            MotorCommand("move-left", (-0.1, 0.0)),
            MotorCommand("move-right", (0.1, 0.0)),
            MotorCommand("contact", (0.0, 0.0), 0.5),
        )
        experiment = EmbodiedRegulationExperiment(
            world, body, regulator, commands
        )
        initial = experiment.start()
        self.assertEqual(initial.body_signal, (1.0,))
        self.assertEqual(regulator.state, (1.0,))
        self.assertEqual(regulator.memory.experiences, ())

        transition = experiment.step()

        self.assertEqual(transition.before.world_step.sequence + 1,
                         transition.after.world_step.sequence)
        self.assertEqual(len(regulator.memory.experiences), 1)
        self.assertEqual(
            regulator.memory.experiences[0].action_signature,
            transition.command.command_id,
        )
        self.assertEqual(regulator.state, transition.after.body_signal)

    def test_no_hidden_world_contact_count_is_used_as_body_feedback(self):
        world = EmbodiedWorld((
            PhysicalObject("private-object", (0.3, 0.0), 0.2, 0.1, 0.5),
        ))
        body = Body()
        regulator = HomeostaticRegulator((0.0,), (0.0,))
        experiment = EmbodiedRegulationExperiment(
            world, body, regulator, (MotorCommand("still", (0.0, 0.0)),)
        )
        frame = experiment.start()
        self.assertEqual(frame.body_signal, (1.0,))
        self.assertNotEqual(frame.body_signal, (float(frame.world_step.contact_count + 1),))

    def test_start_requires_observable_cue(self):
        experiment = EmbodiedRegulationExperiment(
            EmbodiedWorld(()), Body(),
            HomeostaticRegulator((0.0,), (0.0,)),
            (MotorCommand("still", (0.0, 0.0)),),
        )
        with self.assertRaises(RuntimeError):
            experiment.start()


if __name__ == "__main__":
    unittest.main()
