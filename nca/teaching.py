"""Teacher-led lesson, assignment, response, and review records.

This module stores the teaching cycle. It does not generate semantic answers,
grade work automatically, or advance a learner to another curriculum stage.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from nca.cognition import Observation


_ASSESSMENTS = {"CORRECT", "INCOMPLETE", "INCORRECT", "NOT_ASSESSED"}
_RESPONSE_TYPES = {"ANSWER", "UNSURE", "QUESTION", "DECLINED"}


def _required_text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


@dataclass(frozen=True)
class Lesson:
    lesson_id: str
    teacher_id: str
    title: str
    objective: str
    material: Observation

    def validate(self) -> None:
        for name in ("lesson_id", "teacher_id", "title", "objective"):
            _required_text(getattr(self, name), name)
        if not isinstance(self.material, Observation):
            raise ValueError("lesson material must be an Observation")
        self.material.validate()


@dataclass(frozen=True)
class Exercise:
    exercise_id: str
    prompt: str

    def validate(self) -> None:
        _required_text(self.exercise_id, "exercise_id")
        _required_text(self.prompt, "prompt")


@dataclass(frozen=True)
class Assignment:
    assignment_id: str
    lesson_id: str
    exercises: tuple[Exercise, ...]

    def validate(self) -> None:
        _required_text(self.assignment_id, "assignment_id")
        _required_text(self.lesson_id, "lesson_id")
        if not isinstance(self.exercises, tuple) or not self.exercises:
            raise ValueError("assignment requires at least one exercise")
        for exercise in self.exercises:
            if not isinstance(exercise, Exercise):
                raise ValueError("assignment exercises must be Exercise records")
            exercise.validate()
        ids = [item.exercise_id for item in self.exercises]
        if len(ids) != len(set(ids)):
            raise ValueError("exercise IDs must be unique")


@dataclass(frozen=True)
class Answer:
    exercise_id: str
    response_type: str
    content: str

    def validate(self) -> None:
        _required_text(self.exercise_id, "exercise_id")
        if self.response_type not in _RESPONSE_TYPES:
            raise ValueError("unsupported learner response_type")
        _required_text(self.content, "response content")


@dataclass(frozen=True)
class Submission:
    submission_id: str
    assignment_id: str
    learner_id: str
    answers: tuple[Answer, ...]
    revision_of: str | None = None

    def validate(self, assignment: Assignment) -> None:
        for name in ("submission_id", "assignment_id", "learner_id"):
            _required_text(getattr(self, name), name)
        if self.assignment_id != assignment.assignment_id:
            raise ValueError("submission assignment does not match")
        if not isinstance(self.answers, tuple):
            raise ValueError("submission answers must be a tuple")
        for answer in self.answers:
            if not isinstance(answer, Answer):
                raise ValueError("submission answers must be Answer records")
            answer.validate()
        ids = [item.exercise_id for item in self.answers]
        if len(ids) != len(set(ids)):
            raise ValueError("an exercise may be answered only once per submission")
        unknown = set(ids) - {item.exercise_id for item in assignment.exercises}
        if unknown:
            raise ValueError("submission references an unknown exercise")
        if self.revision_of is not None:
            _required_text(self.revision_of, "revision_of")


@dataclass(frozen=True)
class ItemFeedback:
    exercise_id: str
    assessment: str
    feedback: str
    correction_guidance: str = ""

    def validate(self) -> None:
        _required_text(self.exercise_id, "exercise_id")
        if self.assessment not in _ASSESSMENTS:
            raise ValueError("unsupported assessment")
        _required_text(self.feedback, "feedback")
        if not isinstance(self.correction_guidance, str):
            raise ValueError("correction_guidance must be a string")


@dataclass(frozen=True)
class TeacherReview:
    review_id: str
    submission_id: str
    teacher_id: str
    item_feedback: tuple[ItemFeedback, ...]
    overall_feedback: str

    def validate(self, assignment: Assignment, submission: Submission) -> None:
        for name in ("review_id", "submission_id", "teacher_id", "overall_feedback"):
            _required_text(getattr(self, name), name)
        if self.submission_id != submission.submission_id:
            raise ValueError("review must reference the exact submission being reviewed")
        if not isinstance(self.item_feedback, tuple):
            raise ValueError("item_feedback must be a tuple")
        for item in self.item_feedback:
            if not isinstance(item, ItemFeedback):
                raise ValueError("item_feedback must contain ItemFeedback records")
            item.validate()
        feedback_ids = [item.exercise_id for item in self.item_feedback]
        assignment_ids = {item.exercise_id for item in assignment.exercises}
        if len(feedback_ids) != len(set(feedback_ids)):
            raise ValueError("each exercise may be reviewed only once")
        if set(feedback_ids) != assignment_ids:
            raise ValueError("teacher review must account for every assigned exercise")
        response_by_exercise = {item.exercise_id: item for item in submission.answers}
        for item in self.item_feedback:
            response = response_by_exercise.get(item.exercise_id)
            if response is None and item.assessment != "NOT_ASSESSED":
                raise ValueError("an unanswered exercise must be marked NOT_ASSESSED")
            # Explicit UNSURE/QUESTION/DECLINED responses are preserved as
            # learner behavior. They are not forced into answer correctness.
            # A teacher may leave any response NOT_ASSESSED when it cannot be
            # meaningfully graded from the available evidence.


class TeachingLedger:
    """Append-only in-memory record of teacher-led learning attempts."""

    def __init__(
        self,
        lessons: Iterable[Lesson] = (),
        assignments: Iterable[Assignment] = (),
        submissions: Iterable[Submission] = (),
        reviews: Iterable[TeacherReview] = (),
    ) -> None:
        self._lessons: dict[str, Lesson] = {}
        self._assignments: dict[str, Assignment] = {}
        self._submissions: dict[str, Submission] = {}
        self._reviews: dict[str, TeacherReview] = {}
        self._review_by_submission: dict[str, str] = {}
        for item in lessons:
            self.add_lesson(item)
        for item in assignments:
            self.add_assignment(item)
        for item in submissions:
            self.add_submission(item)
        for item in reviews:
            self.add_review(item)

    @property
    def lessons(self) -> tuple[Lesson, ...]:
        return tuple(self._lessons.values())

    @property
    def assignments(self) -> tuple[Assignment, ...]:
        return tuple(self._assignments.values())

    @property
    def submissions(self) -> tuple[Submission, ...]:
        return tuple(self._submissions.values())

    @property
    def reviews(self) -> tuple[TeacherReview, ...]:
        return tuple(self._reviews.values())

    def add_lesson(self, lesson: Lesson) -> bool:
        lesson.validate()
        return self._append_unique(self._lessons, lesson.lesson_id, lesson, "lesson_id")

    def add_assignment(self, assignment: Assignment) -> bool:
        assignment.validate()
        if assignment.lesson_id not in self._lessons:
            raise ValueError("assignment requires an existing lesson")
        return self._append_unique(
            self._assignments, assignment.assignment_id, assignment, "assignment_id"
        )

    def add_submission(self, submission: Submission) -> bool:
        assignment = self._assignments.get(submission.assignment_id)
        if assignment is None:
            raise ValueError("submission requires an existing assignment")
        submission.validate(assignment)
        if submission.revision_of is not None:
            original = self._submissions.get(submission.revision_of)
            if original is None:
                raise ValueError("revision requires an existing prior submission")
            if self._review_by_submission.get(original.submission_id) is None:
                raise ValueError("revision requires teacher feedback on the prior submission")
            if (
                original.assignment_id != submission.assignment_id
                or original.learner_id != submission.learner_id
            ):
                raise ValueError("revision must belong to the same learner and assignment")
            if original.submission_id == submission.submission_id:
                raise ValueError("submission cannot revise itself")
        return self._append_unique(
            self._submissions, submission.submission_id, submission, "submission_id"
        )

    def add_review(self, review: TeacherReview) -> bool:
        submission = self._submissions.get(review.submission_id)
        if submission is None:
            raise ValueError("review requires an existing submission")
        assignment = self._assignments[submission.assignment_id]
        review.validate(assignment, submission)
        existing_review_id = self._review_by_submission.get(review.submission_id)
        if existing_review_id is not None:
            existing = self._reviews[existing_review_id]
            if existing == review:
                return False
            raise ValueError("submission already has a different teacher review")
        if review.review_id in self._reviews:
            existing = self._reviews[review.review_id]
            if existing == review:
                return False
            raise ValueError("review_id already exists with different content")
        self._reviews[review.review_id] = review
        self._review_by_submission[review.submission_id] = review.review_id
        return True

    @staticmethod
    def _append_unique(records: dict, key: str, item, identity_name: str) -> bool:
        existing = records.get(key)
        if existing is not None:
            if existing == item:
                return False
            raise ValueError(f"{identity_name} already exists with different content")
        records[key] = item
        return True
