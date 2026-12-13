import unittest

from nca.embodied_regulation import HomeostaticRegulator, MotorCandidate


class HomeostaticRegulationTests(unittest.TestCase):
    def setUp(self):
        self.candidates = (
            MotorCandidate("motor:a", (1.0, 0.0)),
            MotorCandidate("motor:b", (0.0, 1.0)),
        )

    def test_initial_deviation_creates_drive_without_named_need(self):
        regulator = HomeostaticRegulator((0.0,), (2.0,))
        self.assertEqual(regulator.deviation, (-2.0,))
        self.assertEqual(regulator.drive_magnitude, 2.0)
        self.assertEqual(regulator.memory.experiences, ())

    def test_new_individual_has_no_preloaded_action_knowledge(self):
        regulator = HomeostaticRegulator((0.0,), (1.0,), seed=4)
        choice = regulator.select({"cue:x"}, self.candidates)
        self.assertEqual(choice.basis, "UNINFORMED_MOTOR_VARIATION")
        self.assertIsNone(choice.predicted_change)
        self.assertEqual(regulator.memory.experiences, ())

    def test_body_feedback_is_stored_only_after_external_action_result(self):
        regulator = HomeostaticRegulator((0.0,), (1.0,), seed=2)
        choice = regulator.select({"cue:x"}, self.candidates)
        _, error = regulator.complete(choice, (0.4,), {"cue:x"})
        self.assertIsNone(error)
        self.assertEqual(regulator.state, (0.4,))
        self.assertEqual(len(regulator.memory.experiences), 1)

    def test_learned_body_change_alters_later_motor_tendency(self):
        regulator = HomeostaticRegulator(
            (0.0,), (1.0,), exploration_probability=0.0, seed=3
        )
        # Direct experience establishes that motor:b moves the internal signal
        # toward its reference while motor:a moves it away.
        regulator.memory.experience(1, {"cue:x"}, "motor:a", (1.0,), (1.5,))
        regulator.memory.experience(2, {"cue:x"}, "motor:b", (1.0,), (0.2,))
        choice = regulator.select({"cue:x"}, self.candidates)
        self.assertEqual(choice.candidate.signature, "motor:b")
        self.assertEqual(choice.basis, "LEARNED_BODY_FEEDBACK")

    def test_prediction_error_updates_future_expectation(self):
        regulator = HomeostaticRegulator(
            (0.0,), (1.0,), exploration_probability=0.0
        )
        regulator.memory.experience(1, {"cue:x"}, "motor:a", (1.0,), (0.5,))
        choice = regulator.select({"cue:x"}, (self.candidates[0],))
        self.assertAlmostEqual(choice.predicted_change[0], -0.5)
        _, error = regulator.complete(choice, (0.9,), {"cue:x"})
        self.assertIsNotNone(error)
        self.assertAlmostEqual(error.component_error[0], 0.4)
        updated = regulator.memory.expect({"cue:x"}, "motor:a")
        self.assertAlmostEqual(updated.predicted_change[0], -0.3)

    def test_similar_cue_can_transfer_but_unrelated_cue_cannot(self):
        regulator = HomeostaticRegulator(
            (0.0,), (1.0,), exploration_probability=0.0
        )
        regulator.memory.experience(1, {"rough", "near"}, "motor:b", (1.0,), (0.2,))
        transferred = regulator.select({"rough", "near", "dim"}, (self.candidates[1],))
        unrelated = regulator.select({"smooth", "far"}, (self.candidates[1],))
        self.assertEqual(transferred.basis, "LEARNED_BODY_FEEDBACK")
        self.assertEqual(unrelated.basis, "UNINFORMED_MOTOR_VARIATION")

    def test_regulator_does_not_receive_world_state_or_object_semantics(self):
        regulator = HomeostaticRegulator((0.0, 0.0), (1.0, 1.0))
        choice = regulator.select({"visual:2", "distance:3"}, self.candidates)
        self.assertFalse(hasattr(choice, "world"))
        self.assertFalse(hasattr(choice, "object_id"))
        self.assertFalse(hasattr(choice, "object_type"))

    def test_invalid_dimensions_and_stale_selection_are_rejected(self):
        with self.assertRaises(ValueError):
            HomeostaticRegulator((0.0,), (0.0, 1.0))
        regulator = HomeostaticRegulator((0.0,), (1.0,))
        choice = regulator.select({"cue:x"}, self.candidates)
        regulator.state = (0.5,)
        with self.assertRaises(ValueError):
            regulator.complete(choice, (0.0,), {"cue:x"})


if __name__ == "__main__":
    unittest.main()
