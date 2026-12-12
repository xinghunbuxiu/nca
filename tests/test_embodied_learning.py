import unittest

from nca.embodied_learning import BodilyFeedback, Individual


class EmbodiedLearningTests(unittest.TestCase):
    def test_unexperienced_cue_has_no_learned_prediction(self):
        individual = Individual(hunger=0.5)
        expectation = individual.expectation_for("sensory-pattern-A")
        self.assertEqual(expectation.exposures, 0)
        self.assertEqual(expectation.confidence, 0.0)
        self.assertEqual(expectation.anticipated_discomfort, 0.0)
        self.assertEqual(expectation.expected_hunger_relief, 0.0)

    def test_positive_bodily_outcome_is_learned_from_direct_experience(self):
        individual = Individual(hunger=0.8)
        individual.experience_eating(
            "sensory-pattern-A",
            BodilyFeedback(hunger_relief=0.5, discomfort=0.0),
        )
        expectation = individual.expectation_for("sensory-pattern-A")
        self.assertEqual(expectation.exposures, 1)
        self.assertGreater(expectation.expected_hunger_relief, 0.0)
        self.assertEqual(expectation.anticipated_discomfort, 0.0)

    def test_aversive_outcome_creates_anticipatory_discomfort(self):
        individual = Individual(hunger=0.3)
        individual.experience_eating(
            "sensory-pattern-A",
            BodilyFeedback(hunger_relief=0.0, discomfort=1.0),
        )
        expectation = individual.expectation_for("sensory-pattern-A")
        self.assertGreater(expectation.anticipated_discomfort, 0.0)
        self.assertGreater(expectation.confidence, 0.0)

    def test_severe_hunger_can_overcome_learned_avoidance_tendency(self):
        individual = Individual(hunger=0.2)
        for _ in range(8):
            individual.experience_eating(
                "sensory-pattern-A",
                BodilyFeedback(hunger_relief=0.0, discomfort=1.0),
            )
        low_need_probability = individual.decision_trace(
            "sensory-pattern-A"
        ).eat_probability
        individual.hunger = 1.0
        severe_need_probability = individual.decision_trace(
            "sensory-pattern-A"
        ).eat_probability
        self.assertLess(low_need_probability, severe_need_probability)
        self.assertGreater(severe_need_probability, 0.5)

    def test_cue_specific_learning_does_not_spread_to_unseen_cue(self):
        individual = Individual(hunger=0.4)
        individual.experience_eating(
            "sensory-pattern-A",
            BodilyFeedback(hunger_relief=0.0, discomfort=1.0),
        )
        known = individual.expectation_for("sensory-pattern-A")
        unknown = individual.expectation_for("sensory-pattern-B")
        self.assertGreater(known.anticipated_discomfort, 0.0)
        self.assertEqual(unknown.exposures, 0)
        self.assertEqual(unknown.anticipated_discomfort, 0.0)

    def test_conflicting_outcomes_remain_in_memory_and_change_estimate(self):
        individual = Individual(hunger=0.5)
        individual.experience_eating(
            "sensory-pattern-A",
            BodilyFeedback(hunger_relief=0.0, discomfort=1.0),
        )
        individual.experience_eating(
            "sensory-pattern-A",
            BodilyFeedback(hunger_relief=0.5, discomfort=0.0),
        )
        expectation = individual.expectation_for("sensory-pattern-A")
        self.assertEqual(expectation.exposures, 2)
        self.assertEqual(len(individual.episodes), 2)
        self.assertAlmostEqual(expectation.anticipated_discomfort, 0.25)
        self.assertAlmostEqual(expectation.expected_hunger_relief, 0.125)

    def test_decision_prediction_does_not_change_body_or_memory(self):
        individual = Individual(hunger=0.7)
        individual.experience_eating(
            "sensory-pattern-A",
            BodilyFeedback(hunger_relief=0.2, discomfort=0.4),
        )
        hunger_before = individual.hunger
        episodes_before = individual.episodes
        individual.choose_action("sensory-pattern-A")
        self.assertEqual(individual.hunger, hunger_before)
        self.assertEqual(individual.episodes, episodes_before)

    def test_actual_feedback_not_expectation_changes_hunger(self):
        individual = Individual(hunger=0.9)
        individual.decision_trace("sensory-pattern-A")
        self.assertEqual(individual.hunger, 0.9)
        individual.experience_eating(
            "sensory-pattern-A",
            BodilyFeedback(hunger_relief=0.3, discomfort=0.8),
        )
        self.assertAlmostEqual(individual.hunger, 0.6)

    def test_invalid_feedback_is_rejected(self):
        with self.assertRaises(ValueError):
            BodilyFeedback(hunger_relief=1.1, discomfort=0.0)

    def test_dead_individual_cannot_act_or_learn(self):
        individual = Individual()
        individual.alive = False
        with self.assertRaises(RuntimeError):
            individual.experience_eating(
                "sensory-pattern-A",
                BodilyFeedback(hunger_relief=0.1, discomfort=0.0),
            )


if __name__ == "__main__":
    unittest.main()
