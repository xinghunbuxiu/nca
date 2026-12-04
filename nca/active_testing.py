"""Deterministic selection of tests that separate competing predictions.

This module ranks caller-supplied test proposals. It does not invent tests,
validate predictions, execute experiments, or estimate probabilities.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from typing import Iterable

from nca.hypotheses import Hypothesis


@dataclass(frozen=True)
class TestProposal:
    test_id: str
    question_id: str
    predictions: tuple[tuple[str, str], ...]

    def validate(self) -> None:
        if not isinstance(self.test_id, str) or not self.test_id.strip():
            raise ValueError("test_id must be a non-empty string")
        if not isinstance(self.question_id, str) or not self.question_id.strip():
            raise ValueError("question_id must be a non-empty string")
        if not isinstance(self.predictions, tuple) or len(self.predictions) < 2:
            raise ValueError("predictions must contain at least two hypothesis outcomes")
        hypothesis_ids = []
        for row in self.predictions:
            if not isinstance(row, tuple) or len(row) != 2:
                raise ValueError("each prediction must be a (hypothesis_id, outcome) pair")
            hypothesis_id, outcome = row
            if not isinstance(hypothesis_id, str) or not hypothesis_id.strip():
                raise ValueError("prediction hypothesis_id must be non-empty")
            if not isinstance(outcome, str) or not outcome.strip():
                raise ValueError("predicted outcome must be non-empty")
            hypothesis_ids.append(hypothesis_id)
        if len(hypothesis_ids) != len(set(hypothesis_ids)):
            raise ValueError("duplicate hypothesis prediction")


@dataclass(frozen=True)
class TestRanking:
    test_id: str
    separated_pairs: int
    total_pairs: int
    separation_ratio: float
    distinct_outcomes: int


def rank_discriminating_tests(
    hypotheses: Iterable[Hypothesis],
    proposals: Iterable[TestProposal],
    used_test_ids: Iterable[str] = (),
) -> tuple[TestRanking, ...]:
    """Rank tests by how many hypothesis pairs predict different outcomes."""
    hypothesis_items = tuple(hypotheses)
    if len(hypothesis_items) < 2:
        raise ValueError("at least two competing hypotheses are required")
    question_ids = {item.question_id for item in hypothesis_items}
    if len(question_ids) != 1:
        raise ValueError("hypotheses must belong to one question_id")
    expected_ids = {item.hypothesis_id for item in hypothesis_items}
    if len(expected_ids) != len(hypothesis_items):
        raise ValueError("hypothesis IDs must be unique")
    used = set(used_test_ids)
    rankings = []
    seen_tests = set()
    total_pairs = len(tuple(combinations(sorted(expected_ids), 2)))
    for proposal in proposals:
        proposal.validate()
        if proposal.question_id != next(iter(question_ids)):
            raise ValueError("test proposal belongs to a different question")
        if proposal.test_id in seen_tests:
            raise ValueError("duplicate test_id")
        seen_tests.add(proposal.test_id)
        if proposal.test_id in used:
            continue
        outcomes = dict(proposal.predictions)
        if set(outcomes) != expected_ids:
            raise ValueError("each proposal must predict an outcome for every hypothesis")
        separated = sum(
            outcomes[left] != outcomes[right]
            for left, right in combinations(sorted(expected_ids), 2)
        )
        if separated == 0:
            continue
        rankings.append(TestRanking(
            test_id=proposal.test_id,
            separated_pairs=separated,
            total_pairs=total_pairs,
            separation_ratio=separated / total_pairs,
            distinct_outcomes=len(set(outcomes.values())),
        ))
    rankings.sort(key=lambda item: (
        -item.separation_ratio, -item.distinct_outcomes, item.test_id
    ))
    return tuple(rankings)
