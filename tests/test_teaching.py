import unittest

from nca.cognition import Observation
from nca.teaching import (
    Answer, Assignment, Exercise, ItemFeedback, Lesson, Submission,
    TeacherReview, TeachingLedger,
)


class TeachingLedgerTests(unittest.TestCase):
    def setUp(self):
        self.material = Observation.create(
            "lesson-material", "本课材料：水、火、山。", "teacher-material"
        )
        self.lesson = Lesson(
            "lesson-1", "teacher-1", "基础词汇", "理解三个词语的含义",
            self.material,
        )
        self.assignment = Assignment(
            "assignment-1", "lesson-1",
            (
                Exercise("q1", "解释“水”的含义。"),
                Exercise("q2", "用自己的话解释“山”。"),
            ),
        )
        self.ledger = TeachingLedger()
        self.ledger.add_lesson(self.lesson)
        self.ledger.add_assignment(self.assignment)

    def review_for(self, submission_id):
        return TeacherReview(
            f"review-{submission_id}", submission_id, "teacher-1",
            (
                ItemFeedback("q1", "CORRECT", "含义表达正确。"),
                ItemFeedback("q2", "NOT_ASSESSED", "本题没有提交答案。"),
            ),
            "完成了部分作业，继续完成第二题。",
        )

    def test_teacher_supplies_material_objective_and_exercises(self):
        self.assertEqual(self.ledger.lessons, (self.lesson,))
        self.assertEqual(self.ledger.assignments, (self.assignment,))
        self.assertEqual(self.lesson.material.content, "本课材料：水、火、山。")
        self.assertEqual(self.assignment.exercises[0].prompt, "解释“水”的含义。")

    def test_submission_preserves_student_answer_and_allows_partial_work(self):
        submission = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("q1", "水是一种常见液体。"),),
        )
        self.assertTrue(self.ledger.add_submission(submission))
        self.assertFalse(self.ledger.add_submission(submission))
        self.assertEqual(self.ledger.submissions[0].answers[0].content, "水是一种常见液体。")

    def test_teacher_review_must_account_for_unanswered_questions(self):
        submission = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("q1", "水是一种常见液体。"),),
        )
        self.ledger.add_submission(submission)
        review = self.review_for("submission-1")
        self.assertTrue(self.ledger.add_review(review))
        self.assertFalse(self.ledger.add_review(review))
        self.assertEqual(len(self.ledger.reviews), 1)

    def test_review_cannot_mark_missing_answer_as_correct(self):
        submission = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("q1", "水是一种常见液体。"),),
        )
        self.ledger.add_submission(submission)
        review = TeacherReview(
            "review-1", "submission-1", "teacher-1",
            (
                ItemFeedback("q1", "CORRECT", "正确。"),
                ItemFeedback("q2", "CORRECT", "正确。"),
            ),
            "已批改。",
        )
        with self.assertRaisesRegex(ValueError, "unanswered exercise"):
            self.ledger.add_review(review)

    def test_review_cannot_omit_an_assigned_question(self):
        submission = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("q1", "水是一种常见液体。"),),
        )
        self.ledger.add_submission(submission)
        review = TeacherReview(
            "review-1", "submission-1", "teacher-1",
            (ItemFeedback("q1", "CORRECT", "正确。"),),
            "已批改。",
        )
        with self.assertRaisesRegex(ValueError, "every assigned exercise"):
            self.ledger.add_review(review)

    def test_revision_is_a_new_submission_linked_to_reviewed_original(self):
        original = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("q1", "水是液体。"),),
        )
        revised = Submission(
            "submission-2", "assignment-1", "nca-student",
            (Answer("q1", "水是无色、无味的常见液体。"),),
            revision_of="submission-1",
        )
        self.ledger.add_submission(original)
        self.ledger.add_review(self.review_for("submission-1"))
        self.ledger.add_submission(revised)
        self.assertEqual(len(self.ledger.submissions), 2)
        self.assertEqual(self.ledger.submissions[0].answers[0].content, "水是液体。")
        self.assertEqual(self.ledger.submissions[1].revision_of, "submission-1")

    def test_revision_requires_teacher_feedback(self):
        original = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("q1", "水是液体。"),),
        )
        revised = Submission(
            "submission-2", "assignment-1", "nca-student",
            (Answer("q1", "水是无色、无味的常见液体。"),),
            revision_of="submission-1",
        )
        self.ledger.add_submission(original)
        with self.assertRaisesRegex(ValueError, "requires teacher feedback"):
            self.ledger.add_submission(revised)

    def test_revision_must_keep_learner_and_assignment(self):
        original = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("q1", "水是液体。"),),
        )
        self.ledger.add_submission(original)
        self.ledger.add_review(self.review_for("submission-1"))
        other_assignment = Assignment(
            "assignment-2", "lesson-1", (Exercise("q3", "解释“火”。"),)
        )
        self.ledger.add_assignment(other_assignment)
        revised = Submission(
            "submission-2", "assignment-2", "nca-student",
            (Answer("q3", "火是燃烧现象。"),), revision_of="submission-1",
        )
        with self.assertRaisesRegex(ValueError, "same learner and assignment"):
            self.ledger.add_submission(revised)

    def test_submission_cannot_reference_unknown_exercise(self):
        submission = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("unknown", "答案"),),
        )
        with self.assertRaisesRegex(ValueError, "unknown exercise"):
            self.ledger.add_submission(submission)

    def test_a_submission_cannot_be_overwritten(self):
        first = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("q1", "第一次答案"),),
        )
        changed = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("q1", "修改后的答案"),),
        )
        self.ledger.add_submission(first)
        with self.assertRaisesRegex(ValueError, "submission_id already exists"):
            self.ledger.add_submission(changed)


if __name__ == "__main__":
    unittest.main()
