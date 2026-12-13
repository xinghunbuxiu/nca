import unittest

from nca.experience_memory import ExperienceMemory


class ExperienceMemoryTests(unittest.TestCase):
    def test_no_prior_experience_means_no_preloaded_expectation(self):
        memory = ExperienceMemory()
        self.assertIsNone(memory.expect({"signal:a"}, "movement:x"))

    def test_experience_forms_expectation_from_own_body_feedback(self):
        memory = ExperienceMemory()
        memory.experience(1, {"signal:a", "signal:b"}, "movement:x", (0.2,), (0.7,))
        expected = memory.expect({"signal:a", "signal:b"}, "movement:x")
        self.assertIsNotNone(expected)
        self.assertAlmostEqual(expected.predicted_change[0], 0.5)
        self.assertEqual(expected.supporting_experiences, 1)

    def test_similar_new_cue_can_receive_a_transfer_prediction(self):
        memory = ExperienceMemory(minimum_similarity=0.5)
        memory.experience(1, {"rough", "dark"}, "touch", (0.0,), (0.8,))
        expected = memory.expect({"rough", "dark", "near"}, "touch")
        self.assertIsNotNone(expected)
        self.assertAlmostEqual(expected.predicted_change[0], 0.8)
        self.assertLess(expected.confidence, 1.0)

    def test_unrelated_cue_does_not_receive_a_prediction(self):
        memory = ExperienceMemory(minimum_similarity=0.5)
        memory.experience(1, {"rough", "dark"}, "touch", (0.0,), (0.8,))
        self.assertIsNone(memory.expect({"smooth", "bright"}, "touch"))

    def test_prediction_error_is_computed_before_new_outcome_is_stored(self):
        memory = ExperienceMemory()
        memory.experience(1, {"a"}, "act", (0.0,), (0.4,))
        _, error = memory.experience(2, {"a"}, "act", (0.0,), (0.9,))
        self.assertIsNotNone(error)
        self.assertAlmostEqual(error.expected_change[0], 0.4)
        self.assertAlmostEqual(error.actual_change[0], 0.9)
        self.assertAlmostEqual(error.component_error[0], 0.5)
        self.assertAlmostEqual(error.magnitude, 0.5)
        updated = memory.expect({"a"}, "act")
        self.assertAlmostEqual(updated.predicted_change[0], 0.65)

    def test_action_must_match_for_transfer(self):
        memory = ExperienceMemory()
        memory.experience(1, {"a"}, "act-a", (0.0,), (1.0,))
        self.assertIsNone(memory.expect({"a"}, "act-b"))

    def test_sequence_and_body_dimensions_are_checked(self):
        memory = ExperienceMemory()
        memory.experience(1, {"a"}, "act", (0.0,), (1.0,))
        with self.assertRaises(ValueError):
            memory.experience(1, {"a"}, "act", (0.0,), (1.0,))
        with self.assertRaises(ValueError):
            memory.experience(2, {"a"}, "act", (0.0, 0.0), (1.0,))


if __name__ == "__main__":
    unittest.main()
