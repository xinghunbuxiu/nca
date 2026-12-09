"""Evaluate question quality and observed learning change from explicit records.

Human review scores are not automated semantic judgments. Pre/post changes are
descriptive observations, not causal proof that a question caused learning.
"""
from __future__ import annotations
from dataclasses import dataclass
from math import isfinite
from statistics import fmean
from typing import Iterable

REVIEW_DIMENSIONS = ("gap_relevance", "answerability", "non_leading", "discriminative_value")

@dataclass(frozen=True)
class QuestionReview:
    review_id: str
    question_id: str
    criterion_id: str
    reviewer_id: str
    gap_relevance: int
    answerability: int
    non_leading: int
    discriminative_value: int
    rationale: str
    evidence_refs: tuple[str, ...]

    def validate(self) -> None:
        for field in ("review_id", "question_id", "criterion_id", "reviewer_id", "rationale"):
            _required(getattr(self, field), field)
        for field in REVIEW_DIMENSIONS:
            value = getattr(self, field)
            if type(value) is not int or not 0 <= value <= 4:
                raise ValueError(f"{field} must be an integer from 0 to 4")
        if not isinstance(self.evidence_refs, tuple) or not self.evidence_refs:
            raise ValueError("evidence_refs must be a non-empty tuple")
        if any(not isinstance(ref, str) or not ref.strip() for ref in self.evidence_refs):
            raise ValueError("evidence references must be non-empty strings")
        if len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("evidence references must be unique")

@dataclass(frozen=True)
class LearningOutcome:
    outcome_id: str
    question_id: str
    learner_id: str
    direct_pre: float
    direct_post: float
    transfer_pre: float
    transfer_post: float

    def validate(self) -> None:
        for field in ("outcome_id", "question_id", "learner_id"):
            _required(getattr(self, field), field)
        for field in ("direct_pre", "direct_post", "transfer_pre", "transfer_post"):
            value = getattr(self, field)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{field} must be a numeric score")
            if not isfinite(value) or not 0 <= value <= 1:
                raise ValueError(f"{field} must be finite and between 0 and 1")

@dataclass(frozen=True)
class QuestionEvaluation:
    question_id: str
    criterion_id: str
    review_count: int
    mean_gap_relevance: float | None
    mean_answerability: float | None
    mean_non_leading: float | None
    mean_discriminative_value: float | None
    outcome_count: int
    mean_direct_gain: float | None
    mean_transfer_gain: float | None

@dataclass(frozen=True)
class LearningQuestionEvaluation:
    task_id: str
    questions: tuple[QuestionEvaluation, ...]

def evaluate_learning_questions(*, plan, reviews: Iterable[QuestionReview],
                                outcomes: Iterable[LearningOutcome]) -> LearningQuestionEvaluation:
    """Aggregate explicit independent reviews and paired pre/post observations."""
    _required(plan.task_id, "plan.task_id")
    question_map = {}
    for question in plan.questions:
        if question.question_id in question_map:
            raise ValueError("question IDs in plan must be unique")
        question_map[question.question_id] = question
    review_rows, outcome_rows = tuple(reviews), tuple(outcomes)
    review_ids, reviewer_pairs = set(), set()
    grouped_reviews = {key: [] for key in question_map}
    for review in review_rows:
        review.validate()
        if review.review_id in review_ids:
            raise ValueError("review IDs must be unique")
        review_ids.add(review.review_id)
        question = question_map.get(review.question_id)
        if question is None:
            raise ValueError("review references an unknown question")
        if review.criterion_id != question.criterion_id:
            raise ValueError("review criterion does not match question criterion")
        pair = (review.question_id, review.reviewer_id)
        if pair in reviewer_pairs:
            raise ValueError("a reviewer may review a question only once")
        reviewer_pairs.add(pair)
        grouped_reviews[review.question_id].append(review)
    outcome_ids, learner_pairs = set(), set()
    grouped_outcomes = {key: [] for key in question_map}
    for outcome in outcome_rows:
        outcome.validate()
        if outcome.outcome_id in outcome_ids:
            raise ValueError("outcome IDs must be unique")
        outcome_ids.add(outcome.outcome_id)
        if outcome.question_id not in question_map:
            raise ValueError("outcome references an unknown question")
        pair = (outcome.question_id, outcome.learner_id)
        if pair in learner_pairs:
            raise ValueError("a learner may have only one paired outcome per question")
        learner_pairs.add(pair)
        grouped_outcomes[outcome.question_id].append(outcome)
    results = []
    for question in plan.questions:
        q_reviews = grouped_reviews[question.question_id]
        q_outcomes = grouped_outcomes[question.question_id]
        means = {dimension: (fmean(getattr(row, dimension) for row in q_reviews) / 4
                             if q_reviews else None) for dimension in REVIEW_DIMENSIONS}
        results.append(QuestionEvaluation(
            question_id=question.question_id, criterion_id=question.criterion_id,
            review_count=len(q_reviews), mean_gap_relevance=means["gap_relevance"],
            mean_answerability=means["answerability"], mean_non_leading=means["non_leading"],
            mean_discriminative_value=means["discriminative_value"],
            outcome_count=len(q_outcomes),
            mean_direct_gain=(fmean(row.direct_post-row.direct_pre for row in q_outcomes)
                              if q_outcomes else None),
            mean_transfer_gain=(fmean(row.transfer_post-row.transfer_pre for row in q_outcomes)
                                if q_outcomes else None),
        ))
    return LearningQuestionEvaluation(task_id=plan.task_id, questions=tuple(results))

def _required(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
