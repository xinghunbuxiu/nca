"""A bounded, auditable hypothesis-test episode.

The episode orchestrator selects among caller-supplied proposals, asks an
injected environment to execute the selected test, and appends evidence.
It does not generate hypotheses/proposals or choose a winning explanation.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable

from nca.active_testing import TestProposal, rank_discriminating_tests
from nca.cognition import Observation
from nca.hypotheses import Hypothesis, HypothesisEvidence, HypothesisRecord


@dataclass(frozen=True)
class TestResult:
    test_id: str
    observation: Observation
    outcome: str

    def validate(self) -> None:
        if not isinstance(self.test_id, str) or not self.test_id.strip():
            raise ValueError("test_id must be a non-empty string")
        if not isinstance(self.outcome, str) or not self.outcome.strip():
            raise ValueError("outcome must be a non-empty string")
        self.observation.validate()


@dataclass(frozen=True)
class EpisodeStep:
    test_id: str
    outcome: str
    evidence_relations: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class EpisodeReport:
    steps: tuple[EpisodeStep, ...]
    used_test_ids: tuple[str, ...]
    remaining_budget: int
    unresolved_hypothesis_ids: tuple[str, ...]
    observations: tuple[Observation, ...]


def run_bounded_episode(
    *,
    hypotheses: Iterable[Hypothesis],
    proposals: Iterable[TestProposal],
    initial_observations: Iterable[Observation],
    execute_test: Callable[[str], TestResult],
    test_budget: int,
) -> tuple[HypothesisRecord, EpisodeReport]:
    """Run at most test_budget tests; preserve all candidates without winner selection."""
    hypothesis_items = tuple(hypotheses)
    proposal_items = tuple(proposals)
    observations = tuple(initial_observations)
    if type(test_budget) is not int or test_budget < 0:
        raise ValueError("test_budget must be a non-negative integer")
    if not hypothesis_items:
        raise ValueError("at least one hypothesis is required")
    question_ids = {item.question_id for item in hypothesis_items}
    if len(question_ids) != 1:
        raise ValueError("all hypotheses must address one question")
    record = HypothesisRecord(
        observation_ids=(item.observation_id for item in observations),
        hypotheses=hypothesis_items,
    )
    observation_by_id: dict[str, Observation] = {}
    for item in observations:
        item.validate()
        existing = observation_by_id.get(item.observation_id)
        if existing is not None and existing != item:
            raise ValueError("observation_id reused with different content")
        observation_by_id[item.observation_id] = item

    used: list[str] = []
    steps: list[EpisodeStep] = []
    while len(used) < test_budget:
        rankings = rank_discriminating_tests(
            hypothesis_items, proposal_items, used_test_ids=used
        )
        if not rankings:
            break
        selected_id = rankings[0].test_id
        result = execute_test(selected_id)
        if not isinstance(result, TestResult):
            raise TypeError("execute_test must return TestResult")
        result.validate()
        if result.test_id != selected_id:
            raise ValueError("environment returned a result for a different test")
        existing_observation = observation_by_id.get(result.observation.observation_id)
        if existing_observation is not None and existing_observation != result.observation:
            raise ValueError("observation_id reused with different content")
        observation_by_id[result.observation.observation_id] = result.observation
        record.add_observation_reference(result.observation.observation_id)
        predicted = next(p for p in proposal_items if p.test_id == selected_id)
        prediction_map = dict(predicted.predictions)
        relations: list[tuple[str, str]] = []
        for hypothesis in hypothesis_items:
            relation = (
                "SUPPORTS" if prediction_map[hypothesis.hypothesis_id] == result.outcome
                else "CHALLENGES"
            )
            evidence_id = f"{selected_id}:{hypothesis.hypothesis_id}"
            record.add_evidence(HypothesisEvidence(
                evidence_id=evidence_id,
                hypothesis_id=hypothesis.hypothesis_id,
                observation_id=result.observation.observation_id,
                relation=relation,
                note=(
                    f"Declared prediction={prediction_map[hypothesis.hypothesis_id]!r}; "
                    f"observed outcome={result.outcome!r}. "
                    "This relation is limited to this test and declared prediction."
                ),
            ))
            relations.append((hypothesis.hypothesis_id, relation))
        used.append(selected_id)
        steps.append(EpisodeStep(selected_id, result.outcome, tuple(relations)))

    return record, EpisodeReport(
        steps=tuple(steps),
        used_test_ids=tuple(used),
        remaining_budget=test_budget - len(used),
        unresolved_hypothesis_ids=tuple(item.hypothesis_id for item in hypothesis_items),
        observations=tuple(observation_by_id.values()),
    )
