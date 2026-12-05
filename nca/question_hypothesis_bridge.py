"""Connect article questions to caller-supplied hypotheses and tests."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable
from nca.active_testing import TestProposal, TestRanking, rank_discriminating_tests
from nca.hypotheses import Hypothesis
from nca.question_generation import ResearchQuestion

@dataclass(frozen=True)
class QuestionHypothesisPlan:
    question_id: str
    candidate_id: str
    context_ids: tuple[str, ...]
    source_ids: tuple[str, ...]
    hypothesis_ids: tuple[str, ...]
    proposal_ids: tuple[str, ...]
    ranked_tests: tuple[TestRanking, ...]
    automation_boundary: str = "CALLER_SUPPLIED_HYPOTHESES_AND_PREDICTIONS"
    interpretation: str = "PLANNING_ONLY"

def build_question_hypothesis_plan(
    question: ResearchQuestion,
    hypotheses: Iterable[Hypothesis],
    proposals: Iterable[TestProposal],
    used_test_ids: Iterable[str] = (),
) -> QuestionHypothesisPlan:
    """Validate provenance and rank supplied tests; generate no knowledge."""
    question.validate()
    hypothesis_items = tuple(hypotheses)
    proposal_items = tuple(proposals)
    if len(hypothesis_items) < 2:
        raise ValueError("at least two caller-supplied hypotheses are required")
    for hypothesis in hypothesis_items:
        hypothesis.validate()
        if hypothesis.question_id != question.question_id:
            raise ValueError("hypothesis belongs to a different research question")
    rankings = rank_discriminating_tests(hypothesis_items, proposal_items, used_test_ids)
    return QuestionHypothesisPlan(
        question_id=question.question_id,
        candidate_id=question.candidate_id,
        context_ids=question.context_ids,
        source_ids=question.source_ids,
        hypothesis_ids=tuple(item.hypothesis_id for item in hypothesis_items),
        proposal_ids=tuple(item.test_id for item in proposal_items),
        ranked_tests=rankings,
    )
