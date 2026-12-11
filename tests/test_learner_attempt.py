import unittest

from nca.cognitive_cycle import CognitiveCycle
from nca.learner_attempt import LearnerAttempt
from nca.teaching import Exercise


class LearnerAttemptTests(unittest.TestCase):
    def setUp(self):
        self.cycle = CognitiveCycle()
        self.cycle.observe("猫属于动物。", "lesson")
        self.learner = LearnerAttempt(self.cycle)

    def test_supported_question_with_evidence_produces_answer_and_proof(self):
        result = self.learner.attempt(Exercise("q1", "猫属于动物吗？"))
        self.assertEqual(result.prompt_status, "SUPPORTED")
        self.assertEqual(result.response_type, "ANSWER")
        self.assertEqual(result.content, "是。")
        self.assertTrue(result.evidence)
        result.validate()

    def test_supported_question_without_evidence_is_unsure(self):
        result = self.learner.attempt(Exercise("q2", "猫属于植物吗？"))
        self.assertEqual(result.prompt_status, "SUPPORTED")
        self.assertEqual(result.response_type, "UNSURE")
        self.assertIn("没有足够证据", result.content)
        self.assertEqual(result.evidence, ())

    def test_unsupported_question_is_not_fabricated_as_unsure_or_answer(self):
        result = self.learner.attempt(Exercise("q3", "请用自己的话解释猫。"))
        self.assertEqual(result.prompt_status, "UNSUPPORTED_PROMPT")
        self.assertIsNone(result.response_type)
        self.assertIsNone(result.content)
        self.assertIsNone(result.response_sha256)

    def test_original_prompt_and_response_are_hashed(self):
        result = self.learner.attempt(Exercise("q1", "猫属于动物吗？"))
        self.assertEqual(len(result.prompt_sha256), 64)
        self.assertEqual(len(result.response_sha256), 64)
        self.assertTrue(result.attempted_at.endswith("+00:00"))

    def test_unsupported_prompt_cannot_carry_a_fabricated_response(self):
        result = self.learner.attempt(Exercise("q3", "解释猫。"))
        invalid = type(result)(
            exercise_id=result.exercise_id,
            prompt=result.prompt,
            prompt_sha256=result.prompt_sha256,
            prompt_status="UNSUPPORTED_PROMPT",
            response_type="ANSWER",
            content="猫是动物。",
            response_sha256="0" * 64,
            evidence=(),
            attempted_at=result.attempted_at,
        )
        with self.assertRaisesRegex(ValueError, "fabricated response"):
            invalid.validate()


if __name__ == "__main__":
    unittest.main()
