import unittest
from types import SimpleNamespace

from nca.learning_question_generation import LearningTarget, generate_learning_questions


class LearningQuestionGenerationTests(unittest.TestCase):
    def setUp(self):
        self.diagnosis = SimpleNamespace(
            task_id="water-cycle-task",
            gap_criterion_ids=("freshwater-access", "warming-impact"),
        )

    def test_generates_questions_only_for_open_gaps(self):
        plan = generate_learning_questions(
            diagnosis=self.diagnosis,
            targets=(
                LearningTarget(
                    "warming-impact", "warming and rainfall extremes",
                    "EXPLAIN_CAUSALITY", "causal explanation",
                    "compare against independent climate evidence", 2,
                ),
                LearningTarget(
                    "freshwater-access", "regional freshwater availability",
                    "EXPLAIN_MECHANISM", "mechanism with evidence",
                    "check against hydrological data", 1,
                ),
            ),
        )
        self.assertEqual(plan.uncovered_gap_ids, ())
        self.assertEqual([q.criterion_id for q in plan.questions],
                         ["warming-impact", "freshwater-access"])
        self.assertIn("What causes", plan.questions[0].question_text)
        self.assertEqual(plan.questions[0].expected_answer_type, "causal explanation")
        self.assertIn("warming-impact", plan.questions[0].rationale)

    def test_chinese_question_template(self):
        plan = generate_learning_questions(
            diagnosis=self.diagnosis,
            targets=(LearningTarget(
                "freshwater-access", "区域淡水可用性", "DEFINE",
                "定义和关键属性", "核对权威水文资料", language="zh",
            ),),
        )
        self.assertIn("是什么意思", plan.questions[0].question_text)
        self.assertEqual(plan.uncovered_gap_ids, ("warming-impact",))

    def test_rejects_target_for_closed_or_unknown_gap(self):
        with self.assertRaisesRegex(ValueError, "open diagnosed gap"):
            generate_learning_questions(
                diagnosis=self.diagnosis,
                targets=(LearningTarget(
                    "already-known", "a concept", "DEFINE", "definition", "source check"
                ),),
            )

    def test_rejects_duplicate_targets(self):
        target = LearningTarget("freshwater-access", "freshwater access", "DEFINE",
                                "definition", "source check")
        with self.assertRaisesRegex(ValueError, "one target per criterion"):
            generate_learning_questions(
                diagnosis=self.diagnosis, targets=(target, target)
            )

    def test_rejects_unknown_intent(self):
        with self.assertRaisesRegex(ValueError, "unsupported"):
            generate_learning_questions(
                diagnosis=self.diagnosis,
                targets=(LearningTarget(
                    "freshwater-access", "freshwater access", "GUESS",
                    "answer", "test",
                ),),
            )

    def test_deterministic_question_ids_and_order(self):
        target = LearningTarget("freshwater-access", "freshwater access", "DEFINE",
                                "definition", "source check")
        a = generate_learning_questions(diagnosis=self.diagnosis, targets=(target,))
        b = generate_learning_questions(diagnosis=self.diagnosis, targets=(target,))
        self.assertEqual(a, b)
        self.assertEqual(a.questions[0].question_id,
                         "water-cycle-task:freshwater-access:define")


if __name__ == "__main__":
    unittest.main()
