"""Orchestrate a bounded learning cycle with a strict evidence-review boundary.

Action executors return raw evidence candidates only. Criterion assessments are
created exclusively by the separately injected evidence-review stage.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Callable, Iterable

from nca.learning_cost_ledger import CostedResult, CostEntry, LearningCostLedger
from nca.learning_action_review import (
    ActionOutcomeAssessment, LearningActionReview, ObservedLearningAction,
    PlannedLearningAction, review_learning_action,
)
from nca.learning_action_selection import (
    LearningActionOption, LearningActionPlan, LearningGapRequirement,
    select_learning_actions,
)
from nca.learning_evidence_review import (
    CriterionEvidenceBundle, CriterionEvidenceReview,
)
from nca.learning_gap_diagnosis import (
    CriterionAssessment, EvidenceLineage, GapDiagnosis, SuccessCriterion,
    diagnose_learning_gaps,
)
from nca.learning_question_generation import (
    GeneratedLearningQuestion, LearningQuestionPlan, LearningTarget,
    generate_learning_questions,
)


@dataclass(frozen=True)
class CriterionClaimProposal:
    """A task-scoped claim supplied independently of the action executor."""
    criterion_id: str
    claim: dict[str, Any]


@dataclass(frozen=True)
class LearningActionExecution:
    """Observed action plus raw, criterion-tagged evidence candidates; never assessments."""
    observed: ObservedLearningAction
    evidence_candidates: tuple[dict[str, Any], ...]


@dataclass(frozen=True)
class LearningDecisionEvent:
    sequence: int
    event_type: str
    action_id: str | None
    details: tuple[str, ...]


@dataclass(frozen=True)
class LearningDecisionIteration:
    question_plan: LearningQuestionPlan
    action_plan: LearningActionPlan
    selected_action_id: str | None
    action_review: LearningActionReview | None
    diagnosis_after: GapDiagnosis
    execution: LearningActionExecution | None = None
    evidence_reviews: tuple[CriterionEvidenceReview, ...] = ()


@dataclass(frozen=True)
class LearningDecisionCycleReport:
    task_id: str
    initial_diagnosis: GapDiagnosis
    final_diagnosis: GapDiagnosis
    iterations: tuple[LearningDecisionIteration, ...]
    events: tuple[LearningDecisionEvent, ...]
    planned_budget: int
    actual_cost: int
    stop_reason: str
    cost_entries: tuple[CostEntry, ...] = ()
    automatic_knowledge_acceptance: bool = False


ActionExecutor = Callable[
    [LearningActionOption, tuple[GeneratedLearningQuestion, ...]],
    LearningActionExecution,
]
EvidenceReviewer = Callable[
    [tuple[CriterionEvidenceBundle, ...]],
    CostedResult[tuple[CriterionEvidenceReview, ...]],
]
ActionOutcomeReviewer = Callable[[ObservedLearningAction], CostedResult[ActionOutcomeAssessment | None]]
ActionReviewerQualification = Callable[[str, str, str, str], bool]


def run_learning_decision_cycle(
    *,
    task_id: str,
    criteria: Iterable[SuccessCriterion],
    initial_assessments: Iterable[CriterionAssessment],
    initial_evidence_lineage: Iterable[EvidenceLineage],
    targets: Iterable[LearningTarget],
    gap_requirements: Iterable[LearningGapRequirement],
    actions: Iterable[LearningActionOption],
    available_permissions: Iterable[str],
    budget: int,
    budget_unit: str,
    action_executor_id: str,
    action_executor_version: str,
    max_actions: int,
    claim_proposals: Iterable[CriterionClaimProposal],
    execute_action: ActionExecutor,
    review_evidence: EvidenceReviewer,
    review_action_outcome: ActionOutcomeReviewer,
    qualify_action_reviewer: ActionReviewerQualification,
    event_sink: Callable[[LearningDecisionEvent], None] | None = None,
) -> LearningDecisionCycleReport:
    """Run a bounded cycle; only the independent reviewer can create assessments.

    The executor cannot supply CriterionAssessment or EvidenceLineage objects.
    The reviewer is an injected policy boundary, not inherently a trusted oracle.
    """
    if not callable(execute_action):
        raise ValueError("execute_action must be callable")
    if not callable(review_evidence):
        raise ValueError("review_evidence must be callable")
    if not callable(review_action_outcome):
        raise ValueError("review_action_outcome must be callable")
    if not callable(qualify_action_reviewer):
        raise ValueError("qualify_action_reviewer must be callable")
    if event_sink is not None and not callable(event_sink):
        raise ValueError("event_sink must be callable when provided")
    if type(budget) is not int or budget < 0:
        raise ValueError("budget must be a non-negative integer")
    for field, value in (("budget_unit", budget_unit), ("action_executor_id", action_executor_id), ("action_executor_version", action_executor_version)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be non-empty")
    if type(max_actions) is not int or max_actions < 0:
        raise ValueError("max_actions must be a non-negative integer")

    criterion_rows = tuple(criteria)
    assessment_rows = tuple(initial_assessments)
    lineage_rows = tuple(initial_evidence_lineage)
    target_rows = tuple(targets)
    requirement_rows = tuple(gap_requirements)
    action_rows = tuple(actions)
    permission_rows = tuple(available_permissions)
    proposal_rows = tuple(claim_proposals)

    criterion_ids = {item.criterion_id for item in criterion_rows}
    if len(criterion_ids) != len(criterion_rows):
        raise ValueError("criterion IDs must be unique")
    proposals: dict[str, dict[str, Any]] = {}
    for proposal in proposal_rows:
        if not isinstance(proposal, CriterionClaimProposal):
            raise ValueError("claim_proposals must contain CriterionClaimProposal values")
        if proposal.criterion_id not in criterion_ids:
            raise ValueError("claim proposal references an unknown criterion")
        if proposal.criterion_id in proposals:
            raise ValueError("claim proposals must be unique per criterion")
        if not isinstance(proposal.claim, dict) or not proposal.claim:
            raise ValueError("claim proposal must contain a non-empty claim object")
        proposals[proposal.criterion_id] = proposal.claim

    requirement_map = {}
    for requirement in requirement_rows:
        requirement.validate()
        if requirement.gap_id not in criterion_ids:
            raise ValueError("gap requirement references an unknown criterion")
        if requirement.gap_id in requirement_map:
            raise ValueError("gap requirement IDs must be unique")
        requirement_map[requirement.gap_id] = requirement

    action_ids = set()
    for action in action_rows:
        action.validate()
        if action.action_id in action_ids:
            raise ValueError("action IDs must be unique")
        action_ids.add(action.action_id)
        if set(action.covers_gap_ids) - criterion_ids:
            raise ValueError("action references an unknown criterion")

    diagnosis = diagnose_learning_gaps(
        task_id=task_id, criteria=criterion_rows,
        assessments=assessment_rows, evidence_lineage=lineage_rows,
    )
    initial_diagnosis = diagnosis
    events: list[LearningDecisionEvent] = []
    iterations: list[LearningDecisionIteration] = []

    def record_event(event: LearningDecisionEvent) -> None:
        if event.sequence != len(events) + 1:
            raise ValueError("learning decision event sequence must be contiguous")
        events.append(event)
        if event_sink is not None:
            event_sink(event)

    record_event(LearningDecisionEvent(
        1, "GAPS_DIAGNOSED", None,
        tuple(f"{item.criterion_id}:{item.status}" for item in diagnosis.criteria),
    ))
    used_action_ids: set[str] = set()
    artifacts_by_gap: dict[str, set[str]] = {}
    known_evidence_ids = {item.evidence_id for item in lineage_rows}
    cost_ledger = LearningCostLedger(budget_unit, budget)
    stop_reason = "NO_ACTION_SELECTED"

    while diagnosis.gap_criterion_ids and len(iterations) < max_actions:
        open_gaps = set(diagnosis.gap_criterion_ids)
        missing_requirements = open_gaps - requirement_map.keys()
        if missing_requirements:
            raise ValueError(
                "open gaps lack action requirements: " + ", ".join(sorted(missing_requirements))
            )
        current_targets = tuple(
            target for target in target_rows if target.criterion_id in open_gaps
        )
        question_plan = generate_learning_questions(
            diagnosis=diagnosis, targets=current_targets,
        )
        record_event(LearningDecisionEvent(
            len(events) + 1, "QUESTIONS_GENERATED",
            None, tuple(q.question_id for q in question_plan.questions),
        ))

        current_requirements = tuple(
            replace(
                requirement_map[gap_id],
                existing_artifact_types=tuple(sorted(
                    set(requirement_map[gap_id].existing_artifact_types)
                    | (artifacts_by_gap.get(gap_id, set())
                       & set(requirement_map[gap_id].required_artifact_types))
                )),
            )
            for gap_id in sorted(open_gaps)
        )
        current_actions = tuple(
            replace(action, covers_gap_ids=tuple(
                gap_id for gap_id in action.covers_gap_ids if gap_id in open_gaps
            ))
            for action in action_rows
            if action.action_id not in used_action_ids
            and set(action.covers_gap_ids) & open_gaps
        )
        action_plan = select_learning_actions(
            gaps=current_requirements, actions=current_actions,
            available_permissions=permission_rows,
            budget=cost_ledger.remaining, max_actions=1,
        )
        if not action_plan.selected_actions:
            stop_reason = action_plan.stop_reason
            iterations.append(LearningDecisionIteration(
                question_plan, action_plan, None, None, diagnosis,
            ))
            break

        selected = action_plan.selected_actions[0]
        option = next(item for item in current_actions if item.action_id == selected.action_id)
        used_action_ids.add(option.action_id)
        relevant_questions = tuple(
            q for q in question_plan.questions if q.criterion_id in option.covers_gap_ids
        )
        record_event(LearningDecisionEvent(
            len(events) + 1, "ACTION_SELECTED", option.action_id, (selected.rationale,),
        ))

        record_event(LearningDecisionEvent(
            len(events) + 1, "ACTION_EXECUTION_STARTED", option.action_id,
            ("QUESTION_IDS:" + ",".join(q.question_id for q in relevant_questions),),
        ))
        execution = execute_action(option, relevant_questions)
        if not isinstance(execution, LearningActionExecution):
            raise ValueError("action executor must return LearningActionExecution")
        if not isinstance(execution.evidence_candidates, tuple):
            raise ValueError("evidence_candidates must be a tuple of raw evidence objects")
        observed = execution.observed
        observed.validate()
        if observed.action_id != option.action_id:
            raise ValueError("action executor returned a mismatched action ID")
        record_event(LearningDecisionEvent(
            len(events) + 1, "ACTION_EXECUTION_OBSERVED", option.action_id,
            (
                f"EXECUTION_STATUS:{observed.execution_status}",
                "ARTIFACTS:" + ",".join(observed.actual_artifact_types),
                "EVIDENCE:" + ",".join(observed.evidence_ids),
                f"ACTUAL_COST:{observed.actual_cost}",
            ),
        ))

        candidate_ids: list[str] = []
        candidates_by_criterion: dict[str, list[dict[str, Any]]] = {}
        for candidate in execution.evidence_candidates:
            if not isinstance(candidate, dict):
                raise ValueError("evidence candidates must be raw dictionaries")
            candidate_id = candidate.get("evidence_id")
            criterion_id = candidate.get("criterion_id")
            if not isinstance(candidate_id, str) or not candidate_id.strip():
                raise ValueError("each evidence candidate requires evidence_id")
            if candidate_id in candidate_ids or candidate_id in known_evidence_ids:
                raise ValueError("evidence IDs must be unique across the learning cycle")
            if criterion_id not in option.covers_gap_ids:
                raise ValueError("evidence candidate references a criterion the action did not cover")
            if criterion_id not in proposals:
                raise ValueError("evidence candidate criterion lacks an independent claim proposal")
            candidate_ids.append(candidate_id)
            candidates_by_criterion.setdefault(criterion_id, []).append({
                key: value for key, value in candidate.items() if key != "criterion_id"
            })
        if set(observed.evidence_ids) != set(candidate_ids):
            raise ValueError("observed evidence IDs must exactly match raw evidence candidates")

        cost_ledger = cost_ledger.record(CostEntry(
            f"{option.action_id}:execution", "ACTION_EXECUTION",
            observed.actual_cost, budget_unit, action_executor_id, action_executor_version,
        ))
        if cost_ledger.exceeded:
            stop_reason = "ACTUAL_COST_EXCEEDED_BUDGET"
            iterations.append(LearningDecisionIteration(
                question_plan, action_plan, option.action_id, None, diagnosis, execution, (),
            ))
            break
        action_review_result = review_action_outcome(observed)
        cost_ledger, action_assessment = cost_ledger.record_result(
            operation_id=f"{option.action_id}:action-review",
            stage="ACTION_OUTCOME_REVIEW", result=action_review_result,
        )
        if cost_ledger.exceeded:
            stop_reason = "ACTUAL_COST_EXCEEDED_BUDGET"
            iterations.append(LearningDecisionIteration(
                question_plan, action_plan, option.action_id, None, diagnosis, execution, (),
            ))
            break
        if action_assessment is not None and not isinstance(action_assessment, ActionOutcomeAssessment):
            raise ValueError("action outcome reviewer returned an invalid assessment")
        reviewer_qualified = False
        if action_assessment is not None:
            action_assessment.validate()
            reviewer_qualified = qualify_action_reviewer(
                action_assessment.reviewer_id, action_assessment.reviewer_version,
                action_assessment.policy_id, action_assessment.policy_version,
            )
            if type(reviewer_qualified) is not bool:
                raise ValueError("reviewer qualification result must be boolean")
        action_review = review_learning_action(
            PlannedLearningAction(
                action_id=option.action_id,
                expected_artifact_types=option.produces_artifact_types,
                planned_cost=option.cost,
            ),
            observed, action_assessment, reviewer_qualified=reviewer_qualified,
        )
        record_event(LearningDecisionEvent(
            len(events) + 1, "ACTION_REVIEWED", option.action_id,
            action_review.findings + (
                f"NEXT_STEP:{action_review.next_step}",
                "ARTIFACTS:" + ",".join(observed.actual_artifact_types),
                "EVIDENCE:" + ",".join(observed.evidence_ids),
                f"ACTUAL_COST:{observed.actual_cost}",
                "ACTION_REVIEWER:" + (f"{action_assessment.reviewer_id}@{action_assessment.reviewer_version}:"
                    f"{action_assessment.policy_id}@{action_assessment.policy_version}:qualified={reviewer_qualified}"
                    if action_assessment is not None else "UNASSESSED"),
            ),
        ))

        evidence_reviews: tuple[CriterionEvidenceReview, ...] = ()
        if action_review.next_step != "ASSESS_EVIDENCE":
            stop_reason = action_review.next_step
        elif not execution.evidence_candidates:
            stop_reason = "NO_EVIDENCE_CANDIDATES_RETURNED"
        else:
            bundles = tuple(
                CriterionEvidenceBundle(
                    criterion_id=criterion_id,
                    claim=proposals[criterion_id],
                    evidence=tuple(rows),
                )
                for criterion_id, rows in sorted(candidates_by_criterion.items())
            )
            evidence_review_result = review_evidence(bundles)
            cost_ledger, evidence_reviews = cost_ledger.record_result(
                operation_id=f"{option.action_id}:evidence-review",
                stage="EVIDENCE_REVIEW_AND_ADJUDICATION", result=evidence_review_result,
            )
            if cost_ledger.exceeded:
                stop_reason = "ACTUAL_COST_EXCEEDED_BUDGET"
                iterations.append(LearningDecisionIteration(
                    question_plan, action_plan, option.action_id, action_review, diagnosis, execution, (),
                ))
                break
            if not isinstance(evidence_reviews, tuple) or not evidence_reviews:
                raise ValueError("evidence reviewer must return a non-empty tuple of reviews")
            review_by_criterion: dict[str, CriterionEvidenceReview] = {}
            candidate_ids_by_criterion = {
                key: {row["evidence_id"] for row in rows}
                for key, rows in candidates_by_criterion.items()
            }
            for result in evidence_reviews:
                if not isinstance(result, CriterionEvidenceReview):
                    raise ValueError("evidence reviewer returned an invalid review object")
                assessment = result.assessment
                assessment.validate()
                if assessment.criterion_id not in candidate_ids_by_criterion:
                    raise ValueError("evidence reviewer assessed a criterion without action evidence")
                if assessment.criterion_id in review_by_criterion:
                    raise ValueError("evidence reviewer returned duplicate criterion reviews")
                if not set(assessment.evidence_ids).issubset(
                    candidate_ids_by_criterion[assessment.criterion_id]
                ):
                    raise ValueError("assessment references evidence outside its criterion bundle")
                lineage_ids = {item.evidence_id for item in result.evidence_lineage}
                if lineage_ids != candidate_ids_by_criterion[assessment.criterion_id]:
                    raise ValueError("review lineage must exactly match its criterion evidence bundle")
                for item in result.evidence_lineage:
                    item.validate()
                review_by_criterion[assessment.criterion_id] = result
            if set(review_by_criterion) != set(candidate_ids_by_criterion):
                raise ValueError("evidence reviewer must return exactly one review per evidence-bearing criterion")

            new_assessments = tuple(item.assessment for item in evidence_reviews)
            new_lineage = tuple(
                lineage for item in evidence_reviews for lineage in item.evidence_lineage
            )
            if {item.evidence_id for item in new_lineage} & known_evidence_ids:
                raise ValueError("review lineage reuses evidence IDs from prior learning state")
            assessment_rows += new_assessments
            lineage_rows += new_lineage
            known_evidence_ids.update(item.evidence_id for item in new_lineage)
            for gap_id in option.covers_gap_ids:
                artifacts_by_gap.setdefault(gap_id, set()).update(
                    observed.actual_artifact_types
                )
            diagnosis = diagnose_learning_gaps(
                task_id=task_id, criteria=criterion_rows,
                assessments=assessment_rows, evidence_lineage=lineage_rows,
            )
            record_event(LearningDecisionEvent(
                len(events) + 1, "EVIDENCE_REVIEWED", option.action_id,
                tuple(
                    f"{item.assessment.criterion_id}:{item.adjudication['verdict']}:"
                    f"{item.adjudication['policy']['id']}@{item.adjudication['policy']['version']}"
                    for item in evidence_reviews
                ),
            ))
            record_event(LearningDecisionEvent(
                len(events) + 1, "GAPS_REASSESSED", option.action_id,
                tuple(f"{item.criterion_id}:{item.status}" for item in diagnosis.criteria),
            ))
            stop_reason = (
                "ALL_CRITERIA_SUPPORTED"
                if not diagnosis.gap_criterion_ids else "REPLAN_REQUIRED"
            )

        iterations.append(LearningDecisionIteration(
            question_plan, action_plan, option.action_id, action_review,
            diagnosis, execution, evidence_reviews,
        ))
        if stop_reason != "REPLAN_REQUIRED":
            break

    if not diagnosis.gap_criterion_ids:
        stop_reason = "ALL_CRITERIA_SUPPORTED"
    elif len(iterations) >= max_actions and stop_reason == "REPLAN_REQUIRED":
        stop_reason = "MAXIMUM_ACTION_COUNT_REACHED"
    elif cost_ledger.remaining <= 0 and stop_reason == "REPLAN_REQUIRED":
        stop_reason = "BUDGET_EXHAUSTED"

    return LearningDecisionCycleReport(
        task_id=task_id, initial_diagnosis=initial_diagnosis,
        final_diagnosis=diagnosis, iterations=tuple(iterations),
        events=tuple(events), planned_budget=budget, actual_cost=cost_ledger.total,
        stop_reason=stop_reason, cost_entries=cost_ledger.entries,
        automatic_knowledge_acceptance=False,
    )
