import tempfile
import unittest
from pathlib import Path

from experiments.evaluate_p01_learner_attempts import extract_exercises, run


class P01LearnerAttemptBaselineTests(unittest.TestCase):
    def test_numbered_exercise_extraction_preserves_multiline_prompt_text(self):
        exercises = extract_exercises(
            "# Assignment\n\n## Section\n1. First question\n   detail\n2. Second question\n"
        )
        self.assertEqual([item.exercise_id for item in exercises], ["P01-Q01", "P01-Q02"])
        self.assertIn("detail", exercises[0].prompt)
        self.assertIn("Second question", exercises[1].prompt)

    def test_exercise_numbering_must_be_contiguous(self):
        with self.assertRaisesRegex(ValueError, "contiguous"):
            extract_exercises("1. First\n3. Third\n")

    def test_unknown_evidence_and_unsupported_prompt_are_distinct(self):
        from nca.cognitive_cycle import CognitiveCycle
        from nca.learner_attempt import LearnerAttempt
        from nca.teaching import Exercise

        learner = LearnerAttempt(CognitiveCycle())
        recognized = learner.attempt(Exercise("known-form", "猫属于动物吗？"))
        unsupported = learner.attempt(Exercise("unknown-form", "请解释猫的含义。"))
        self.assertEqual(recognized.prompt_status, "SUPPORTED")
        self.assertEqual(recognized.response_type, "UNSURE")
        self.assertEqual(unsupported.prompt_status, "UNSUPPORTED_PROMPT")
        self.assertIsNone(unsupported.response_type)

    def test_real_p01_assignment_is_probed_without_fabricating_answers(self):
        result = run()
        self.assertEqual(result["aggregate"]["exercise_count"], 12)
        self.assertEqual(result["aggregate"]["unsupported_prompt_count"], 12)
        self.assertEqual(result["aggregate"]["answer_count"], 0)
        self.assertEqual(result["aggregate"]["unsure_count"], 0)
        self.assertEqual(result["aggregate"]["no_response_count"], 12)
        self.assertFalse(result["input_boundary"]["assignment_ingested_as_knowledge"])
        self.assertFalse(result["input_boundary"]["answer_key_loaded"])
        self.assertFalse(result["input_boundary"]["external_model_used"])
        self.assertTrue(result["interpretation"]["prompt_support_assessed"])
        self.assertFalse(result["interpretation"]["assignment_performance_assessed"])


if __name__ == "__main__":
    unittest.main()
