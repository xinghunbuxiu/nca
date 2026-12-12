import unittest

from nca.active_exploration import (
    ActiveExplorer,
    MotorCommand,
    PerceptualHypothesis,
)


def command(identifier, x, y=0.0, contact=0.0):
    return MotorCommand(identifier, (x, y), contact)


class ActiveExplorationTests(unittest.TestCase):
    def setUp(self):
        self.explorer = ActiveExplorer(minimum_similarity=0.5)
        self.left = PerceptualHypothesis("left", frozenset({"round", "red"}))
        self.right = PerceptualHypothesis("right", frozenset({"square", "blue"}))
        self.move = command("move", 1.0)
        self.press = command("press", 0.0, contact=1.0)

    def test_prediction_uses_only_recorded_direct_transitions(self):
        self.assertIsNone(self.explorer.predict(self.left, self.move))
        self.explorer.record_outcome(
            1, self.left.features, self.move, {"round", "red", "near"}
        )
        prediction = self.explorer.predict(self.left, self.move)
        self.assertIsNotNone(prediction)
        self.assertEqual(prediction.predicted_features, frozenset(
            {"round", "red", "near"}
        ))
        self.assertEqual(prediction.supporting_experiences, 1)

    def test_selects_command_with_more_distinguishing_predicted_outcomes(self):
        # Moving is predicted to produce the same perception under both hypotheses.
        self.explorer.record_outcome(
            1, self.left.features, self.move, {"bright", "large"}
        )
        self.explorer.record_outcome(
            2, self.right.features, self.move, {"bright", "large"}
        )
        # Contact has different outcomes in the individual's own prior experience.
        self.explorer.record_outcome(
            3, self.left.features, self.press, {"soft", "deforms"}
        )
        self.explorer.record_outcome(
            4, self.right.features, self.press, {"hard", "unchanged"}
        )
        choice = self.explorer.choose(
            (self.left, self.right), (self.move, self.press)
        )
        self.assertEqual(choice.status, "SELECTED")
        self.assertEqual(choice.command, self.press)
        self.assertGreater(choice.expected_separation, 0.0)

    def test_unknown_action_effect_is_not_invented(self):
        choice = self.explorer.choose((self.left, self.right), (self.press,))
        self.assertEqual(choice.status, "NO_SUPPORTED_PREDICTION")
        self.assertIsNone(choice.command)

    def test_environment_feedback_is_recorded_only_after_execution(self):
        self.explorer.record_outcome(
            1, self.left.features, self.press, {"unexpected", "rough"}
        )
        prediction = self.explorer.predict(self.left, self.press)
        self.assertEqual(prediction.predicted_features, frozenset(
            {"unexpected", "rough"}
        ))
        self.assertFalse(hasattr(prediction, "world_object_id"))
        self.assertFalse(hasattr(prediction, "hidden_properties"))

    def test_conflicting_experiences_reduce_prediction_confidence(self):
        self.explorer.record_outcome(
            1, self.left.features, self.press, {"soft"}
        )
        self.explorer.record_outcome(
            2, self.left.features, self.press, {"hard"}
        )
        prediction = self.explorer.predict(self.left, self.press)
        self.assertEqual(prediction.confidence, 0.5)
        self.assertEqual(prediction.supporting_experiences, 2)

    def test_experience_sequence_must_increase(self):
        self.explorer.record_outcome(
            2, self.left.features, self.press, {"soft"}
        )
        with self.assertRaises(ValueError):
            self.explorer.record_outcome(
                2, self.right.features, self.press, {"hard"}
            )

    def test_action_command_has_no_preloaded_semantic_name(self):
        action = command("motor-01", 0.2, -0.1, 0.4)
        self.assertEqual(action.movement, (0.2, -0.1))
        self.assertFalse(hasattr(action, "skill"))
        self.assertFalse(hasattr(action, "purpose"))


if __name__ == "__main__":
    unittest.main()
