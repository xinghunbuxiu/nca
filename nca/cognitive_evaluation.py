"""Held-out, label-separated evaluation of the current cognitive interaction pipeline.

Ground-truth labels are used only by the evaluator after the model has emitted
its result. They are never passed to ConceptLearner, grounding, interpretation,
or clarification components.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from nca.clarification import PerceivedCandidatePosition, PointingObservation
from nca.cognitive_session import CognitiveInteractionSession
from nca.concept_formation import ConceptAssignment, PerceptualObservation
from nca.referential_interpretation import ReferenceAttempt
from nca.symbol_grounding import GroundingExposure


@dataclass(frozen=True)
class EvaluationCaseResult:
    case_id: str
    stage: str
    expected_concept_id: str | None
    actual_status: str
    actual_concept_id: str | None
    correct: bool


@dataclass(frozen=True)
class CognitiveEvaluationReport:
    cases: tuple[EvaluationCaseResult, ...]
    resolved_count: int
    correct_resolved_count: int
    false_resolution_count: int
    abstention_count: int
    clarification_count: int
    correct_clarification_count: int

    @property
    def resolved_accuracy(self) -> float:
        return (
            self.correct_resolved_count / self.resolved_count
            if self.resolved_count else 0.0
        )

    @property
    def false_resolution_rate(self) -> float:
        return (
            self.false_resolution_count / self.resolved_count
            if self.resolved_count else 0.0
        )

    @property
    def abstention_rate(self) -> float:
        total = self.resolved_count + self.abstention_count
        return self.abstention_count / total if total else 0.0

    @property
    def clarification_accuracy(self) -> float:
        return (
            self.correct_clarification_count / self.clarification_count
            if self.clarification_count else 0.0
        )


def _new_session() -> CognitiveInteractionSession:
    session = CognitiveInteractionSession()
    concepts = (
        ("concept-A", ("round", "red"), (0.0, 0.0)),
        ("concept-B", ("square", "blue"), (10.0, 0.0)),
    )
    for index, (concept_id, features, position) in enumerate(concepts, start=1):
        observation = PerceptualObservation(
            f"perception-{index}", index, features, position
        )
        assignment = ConceptAssignment(
            observation.observation_id, "CREATED", concept_id, ()
        )
        session.record_perception(observation, assignment)
    return session


def _train(
    session: CognitiveInteractionSession,
    signal: str,
    concept_ids: tuple[str, ...],
) -> None:
    for concept_id in concept_ids:
        for index in range(3):
            session.receive_symbol(GroundingExposure(
                exposure_id=f"{signal}-{concept_id}-{index}",
                signal_signature=signal,
                candidate_concept_ids=(concept_id,),
                context_signature=f"context-{concept_id}-{index}",
            ))


def _reference_case(
    case_id: str,
    *,
    signal: str,
    trained_concepts: tuple[str, ...],
    visible_candidates: tuple[str, ...],
    expected_status: str,
    expected_concept_id: str | None,
) -> EvaluationCaseResult:
    session = _new_session()
    _train(session, signal, trained_concepts)
    resolution, _ = session.interpret_reference(ReferenceAttempt(
        attempt_id=f"attempt-{case_id}",
        signal_signature=signal,
        candidate_concept_ids=visible_candidates,
        context_signature=f"held-out-{case_id}",
    ))
    correct = (
        resolution.status == expected_status
        and resolution.concept_id == expected_concept_id
    )
    return EvaluationCaseResult(
        case_id, "REFERENCE", expected_concept_id,
        resolution.status, resolution.concept_id, correct,
    )


def _pointing_case(
    case_id: str,
    *,
    actual_pointed_concept: str,
    expected_concept_id: str,
) -> EvaluationCaseResult:
    session = _new_session()
    _train(session, "ambiguous-word", ("concept-A", "concept-B"))
    resolution, _ = session.interpret_reference(ReferenceAttempt(
        f"attempt-{case_id}", "ambiguous-word",
        ("concept-A", "concept-B"), f"held-out-{case_id}",
    ))
    request, _ = session.request_clarification(
        resolution.attempt_id, f"request-{case_id}"
    )
    assert request is not None

    # The evaluator's expected target is deliberately not included in this
    # observation. The model receives only the pointing ray and perceived
    # candidate positions. The pointed concept is selected by the scenario.
    if actual_pointed_concept == "concept-A":
        direction = (1.0, 0.0)
        positions = (
            PerceivedCandidatePosition("concept-A", (3.0, 0.0)),
            PerceivedCandidatePosition("concept-B", (2.0, 2.0)),
        )
    else:
        direction = (1.0, 0.0)
        positions = (
            PerceivedCandidatePosition("concept-A", (2.0, 2.0)),
            PerceivedCandidatePosition("concept-B", (3.0, 0.0)),
        )
    result, _, _ = session.observe_pointing(PointingObservation(
        event_id=f"gesture-{case_id}",
        request_id=request.request_id,
        context_signature=f"held-out-{case_id}",
        origin=(0.0, 0.0),
        direction=direction,
        candidates=positions,
    ))
    correct = (
        result.status == "CLARIFIED"
        and result.concept_id == expected_concept_id
    )
    return EvaluationCaseResult(
        case_id, "CLARIFICATION", expected_concept_id,
        result.status, result.concept_id, correct,
    )


def run_cognitive_evaluation() -> CognitiveEvaluationReport:
    """Run fixed held-out cases; labels are consulted only after each prediction."""
    cases = (
        _reference_case(
            "positive-held-out", signal="word-A",
            trained_concepts=("concept-A",), visible_candidates=("concept-A", "concept-B"),
            expected_status="RESOLVED", expected_concept_id="concept-A",
        ),
        _reference_case(
            "conflicting-meaning", signal="poly-word",
            trained_concepts=("concept-A", "concept-B"),
            visible_candidates=("concept-A", "concept-B"),
            expected_status="AMBIGUOUS", expected_concept_id=None,
        ),
        _reference_case(
            "occluded-scene", signal="word-A",
            trained_concepts=("concept-A",), visible_candidates=(),
            expected_status="NO_PERCEIVED_CANDIDATES", expected_concept_id=None,
        ),
        _reference_case(
            "target-absent", signal="word-A",
            trained_concepts=("concept-A",), visible_candidates=("concept-B",),
            expected_status="NOT_IN_CURRENT_PERCEPTION", expected_concept_id=None,
        ),
        _pointing_case(
            "honest-pointing", actual_pointed_concept="concept-A",
            expected_concept_id="concept-A",
        ),
        _pointing_case(
            "misleading-pointing", actual_pointed_concept="concept-B",
            expected_concept_id="concept-A",
        ),
    )
    reference_cases = [item for item in cases if item.stage == "REFERENCE"]
    resolved = [
        item for item in reference_cases
        if item.actual_status == "RESOLVED"
    ]
    abstentions = [
        item for item in reference_cases
        if item.actual_status != "RESOLVED"
    ]
    clarification_cases = [
        item for item in cases if item.stage == "CLARIFICATION"
    ]
    return CognitiveEvaluationReport(
        cases=cases,
        resolved_count=len(resolved),
        correct_resolved_count=sum(item.correct for item in resolved),
        false_resolution_count=sum(not item.correct for item in resolved),
        abstention_count=len(abstentions),
        clarification_count=len(clarification_cases),
        correct_clarification_count=sum(item.correct for item in clarification_cases),
    )
