import unittest
from types import SimpleNamespace
from nca.learning_question_evaluation import LearningOutcome, QuestionReview, evaluate_learning_questions

class LearningQuestionEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.plan = SimpleNamespace(task_id="task-1", questions=(
            SimpleNamespace(question_id="q-1", criterion_id="gap-1"),
            SimpleNamespace(question_id="q-2", criterion_id="gap-2"),
        ))
    def review(self, **changes):
        values = dict(review_id="r-1", question_id="q-1", criterion_id="gap-1",
            reviewer_id="reviewer-a", gap_relevance=4, answerability=3, non_leading=4,
            discriminative_value=2, rationale="Targets the missing mechanism.",
            evidence_refs=("criterion:gap-1", "test:blind-review-1"))
        values.update(changes)
        return QuestionReview(**values)
    def outcome(self, **changes):
        values = dict(outcome_id="o-1", question_id="q-1", learner_id="learner-a",
            direct_pre=0.25, direct_post=0.75, transfer_pre=0.0, transfer_post=0.5)
        values.update(changes)
        return LearningOutcome(**values)
    def test_aggregates_review_and_paired_learning_changes(self):
        result = evaluate_learning_questions(plan=self.plan,
            reviews=(self.review(), self.review(review_id="r-2", reviewer_id="reviewer-b",
                gap_relevance=2, answerability=3, non_leading=4, discriminative_value=4)),
            outcomes=(self.outcome(), self.outcome(outcome_id="o-2", learner_id="learner-b",
                direct_pre=0.5, direct_post=0.5, transfer_pre=0.25, transfer_post=0.75)))
        first, second = result.questions
        self.assertEqual(first.review_count, 2)
        self.assertEqual(first.mean_gap_relevance, 0.75)
        self.assertEqual(first.mean_answerability, 0.75)
        self.assertEqual(first.mean_direct_gain, 0.25)
        self.assertEqual(first.mean_transfer_gain, 0.5)
        self.assertEqual(second.review_count, 0)
        self.assertIsNone(second.mean_direct_gain)
    def test_rejects_review_for_unknown_question(self):
        with self.assertRaisesRegex(ValueError, "unknown question"):
            evaluate_learning_questions(plan=self.plan, reviews=(self.review(question_id="missing"),), outcomes=())
    def test_rejects_criterion_mismatch(self):
        with self.assertRaisesRegex(ValueError, "does not match"):
            evaluate_learning_questions(plan=self.plan, reviews=(self.review(criterion_id="wrong"),), outcomes=())
    def test_rejects_duplicate_reviewer_for_same_question(self):
        with self.assertRaisesRegex(ValueError, "only once"):
            evaluate_learning_questions(plan=self.plan, reviews=(self.review(), self.review(review_id="r-2")), outcomes=())
    def test_rejects_invalid_review_scale(self):
        with self.assertRaisesRegex(ValueError, "0 to 4"):
            evaluate_learning_questions(plan=self.plan, reviews=(self.review(gap_relevance=5),), outcomes=())
    def test_rejects_invalid_or_unpaired_outcomes(self):
        with self.assertRaisesRegex(ValueError, "between 0 and 1"):
            evaluate_learning_questions(plan=self.plan, reviews=(), outcomes=(self.outcome(direct_post=1.5),))
        with self.assertRaisesRegex(ValueError, "only one paired outcome"):
            evaluate_learning_questions(plan=self.plan, reviews=(), outcomes=(self.outcome(), self.outcome(outcome_id="o-2")))
    def test_rejects_duplicate_question_ids_in_plan(self):
        duplicated = SimpleNamespace(task_id="task-1", questions=(
            SimpleNamespace(question_id="q-1", criterion_id="gap-1"),
            SimpleNamespace(question_id="q-1", criterion_id="gap-2")))
        with self.assertRaisesRegex(ValueError, "question IDs"):
            evaluate_learning_questions(plan=duplicated, reviews=(), outcomes=())

if __name__ == "__main__":
    unittest.main()
