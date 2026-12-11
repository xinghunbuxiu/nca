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
            (Answer("q1", "ANSWER", "水是一种常见液体。"),),
        )
        self.assertTrue(self.ledger.add_submission(submission))
        self.assertFalse(self.ledger.add_submission(submission))
        self.assertEqual(self.ledger.submissions[0].answers[0].content, "水是一种常见液体。")

    def test_teacher_review_must_account_for_unanswered_questions(self):
        submission = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("q1", "ANSWER", "水是一种常见液体。"),),
        )
        self.ledger.add_submission(submission)
        review = self.review_for("submission-1")
        self.assertTrue(self.ledger.add_review(review))
        self.assertFalse(self.ledger.add_review(review))
        self.assertEqual(len(self.ledger.reviews), 1)

    def test_review_cannot_mark_missing_answer_as_correct(self):
        submission = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("q1", "ANSWER", "水是一种常见液体。"),),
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
            (Answer("q1", "ANSWER", "水是一种常见液体。"),),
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
            (Answer("q1", "ANSWER", "水是液体。"),),
        )
        revised = Submission(
            "submission-2", "assignment-1", "nca-student",
            (Answer("q1", "ANSWER", "水是无色、无味的常见液体。"),),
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
            (Answer("q1", "ANSWER", "水是液体。"),),
        )
        revised = Submission(
            "submission-2", "assignment-1", "nca-student",
            (Answer("q1", "ANSWER", "水是无色、无味的常见液体。"),),
            revision_of="submission-1",
        )
        self.ledger.add_submission(original)
        with self.assertRaisesRegex(ValueError, "requires teacher feedback"):
            self.ledger.add_submission(revised)

    def test_revision_must_keep_learner_and_assignment(self):
        original = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("q1", "ANSWER", "水是液体。"),),
        )
        self.ledger.add_submission(original)
        self.ledger.add_review(self.review_for("submission-1"))
        other_assignment = Assignment(
            "assignment-2", "lesson-1", (Exercise("q3", "解释“火”。"),)
        )
        self.ledger.add_assignment(other_assignment)
        revised = Submission(
            "submission-2", "assignment-2", "nca-student",
            (Answer("q3", "ANSWER", "火是燃烧现象。"),), revision_of="submission-1",
        )
        with self.assertRaisesRegex(ValueError, "same learner and assignment"):
            self.ledger.add_submission(revised)

    def test_submission_cannot_reference_unknown_exercise(self):
        submission = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("unknown", "ANSWER", "答案"),),
        )
        with self.assertRaisesRegex(ValueError, "unknown exercise"):
            self.ledger.add_submission(submission)

    def test_a_submission_cannot_be_overwritten(self):
        first = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("q1", "ANSWER", "第一次答案"),),
        )
        changed = Submission(
            "submission-1", "assignment-1", "nca-student",
            (Answer("q1", "ANSWER", "修改后的答案"),),
        )
        self.ledger.add_submission(first)
        with self.assertRaisesRegex(ValueError, "submission_id already exists"):
            self.ledger.add_submission(changed)


    def test_explicit_unsure_question_and_decline_are_distinct_response_types(self):
        submission = Submission(
            "submission-states", "assignment-1", "nca-student",
            (
                Answer("q1", "UNSURE", "我不知道。"),
                Answer("q2", "QUESTION", "单韵母是什么意思？"),
            ),
        )
        self.ledger.add_submission(submission)
        self.assertEqual(
            [(item.exercise_id, item.response_type, item.content)
             for item in self.ledger.submissions[0].answers],
            [
                ("q1", "UNSURE", "我不知道。"),
                ("q2", "QUESTION", "单韵母是什么意思？"),
            ],
        )

    def test_declined_response_is_not_confused_with_an_omitted_answer(self):
        submission = Submission(
            "submission-declined", "assignment-1", "nca-student",
            (Answer("q1", "DECLINED", "这题我暂时不想回答。"),),
        )
        self.ledger.add_submission(submission)
        self.assertEqual(self.ledger.submissions[0].answers[0].response_type, "DECLINED")
        self.assertEqual(len(self.ledger.submissions[0].answers), 1)

    def test_empty_submission_represents_no_response_to_any_exercise(self):
        submission = Submission(
            "submission-empty", "assignment-1", "nca-student", (),
        )
        self.ledger.add_submission(submission)
        review = TeacherReview(
            "review-empty", "submission-empty", "teacher-1",
            (
                ItemFeedback("q1", "NOT_ASSESSED", "没有提交回答。"),
                ItemFeedback("q2", "NOT_ASSESSED", "没有提交回答。"),
            ),
            "本次没有作答，之后可以继续。",
        )
        self.ledger.add_review(review)
        self.assertEqual(self.ledger.submissions[0].answers, ())

    def test_explicit_uncertainty_can_be_left_ungraded_without_being_rewritten_as_wrong(self):
        submission = Submission(
            "submission-unsure", "assignment-1", "nca-student",
            (Answer("q1", "UNSURE", "我还不明白。"),),
        )
        self.ledger.add_submission(submission)
        review = TeacherReview(
            "review-unsure", "submission-unsure", "teacher-1",
            (
                ItemFeedback("q1", "NOT_ASSESSED", "已识别到知识缺口，先解释概念。"),
                ItemFeedback("q2", "NOT_ASSESSED", "本题没有提交回答。"),
            ),
            "先解决不理解的地方，再做练习。",
        )
        self.ledger.add_review(review)
        self.assertEqual(self.ledger.reviews[0].item_feedback[0].assessment, "NOT_ASSESSED")

    def test_response_type_must_be_explicit_and_supported(self):
        with self.assertRaisesRegex(ValueError, "unsupported learner response_type"):
            Answer("q1", "MAYBE", "内容").validate()

    def test_submitted_answer_may_remain_not_assessed_when_evidence_is_insufficient(self):
        submission = Submission(
            "submission-ungraded", "assignment-1", "nca-student",
            (Answer("q1", "ANSWER", "我猜是这样。"),),
        )
        self.ledger.add_submission(submission)
        review = TeacherReview(
            "review-ungraded", "submission-ungraded", "teacher-1",
            (
                ItemFeedback("q1", "NOT_ASSESSED", "现有材料不足以判断。"),
                ItemFeedback("q2", "NOT_ASSESSED", "本题没有提交回答。"),
            ),
            "暂不判定，先补充证据。",
        )
        self.ledger.add_review(review)
        self.assertEqual(self.ledger.reviews[0].item_feedback[0].assessment, "NOT_ASSESSED")



if __name__ == "__main__":
    unittest.main()
