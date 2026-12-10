"""Orchestrate a bounded, evidence-driven learning decision cycle.

This controller connects structured gap diagnosis, question generation, bounded
action selection, injected action execution, action review, and re-diagnosis.
It does not parse free-form objectives, browse, call an LLM, or assess evidence
truth by itself. Those capabilities must be supplied through explicit inputs
and an injected executor/reviewer boundary.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Callable, Iterable

from nca.learning_action_review import (
    LearningActionReview, ObservedLearningAction, PlannedLearningAction,
    review_learning_action,
)
from nca.learning_action_selection import (
    LearningActionOption, LearningActionPlan, LearningGapRequirement,
    select_learning_actions,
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
class LearningActionExecution:
    """Action output plus independently prepared criterion assessments."""

    observed: ObservedLearningAction
    assessments: tuple[CriterionAssessment, ...]
    evidence_lineage: tuple[EvidenceLineage, ...]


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
    automatic_knowledge_acceptance: bool = False


ActionExecutor = Callable[
    [LearningActionOption, tuple[GeneratedLearningQuestion, ...]],
    LearningActionExecution,
]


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
    max_actions: int,
    execute_action: ActionExecutor,
) -> LearningDecisionCycleReport:
    """Run one bounded decision cycle, replanning after each reviewed action.

    An action is not treated as learning merely because it ran or returned
    artifacts. Only explicitly supplied, lineage-backed assessments enter the
    next diagnosis, and the final report never auto-accepts knowledge.
    """
    if not callable(execute_action):
        raise ValueError("execute_action must be callable")
    if type(budget) is not int or budget < 0:
        raise ValueError("budget must be a non-negative integer")
    if type(max_actions) is not int or max_actions < 0:
        raise ValueError("max_actions must be a non-negative integer")

    criterion_rows = tuple(criteria)
    assessment_rows = tuple(initial_assessments)
    lineage_rows = tuple(initial_evidence_lineage)
    target_rows = tuple(targets)
    requirement_rows = tuple(gap_requirements)
    action_rows = tuple(actions)
    permission_rows = tuple(available_permissions)

    criterion_ids = {item.criterion_id for item in criterion_rows}
    if len(criterion_ids) != len(criterion_rows):
        raise ValueError("criterion IDs must be unique")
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
        task_id=task_id,
        criteria=criterion_rows,
        assessments=assessment_rows,
        evidence_lineage=lineage_rows,
    )
    initial_diagnosis = diagnosis
    events: list[LearningDecisionEvent] = []
    iterations: list[LearningDecisionIteration] = []
    events.append(LearningDecisionEvent(
        1, "GAPS_DIAGNOSED", None,
        tuple(f"{item.criterion_id}:{item.status}" for item in diagnosis.criteria),
    ))
    used_action_ids: set[str] = set()
    artifacts_by_gap: dict[str, set[str]] = {}
    actual_cost = 0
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
        events.append(LearningDecisionEvent(
            len(events) + 1, "QUESTIONS_GENERATED", None,
            tuple(question.question_id for question in question_plan.questions),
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
            gaps=current_requirements,
            actions=current_actions,
            available_permissions=permission_rows,
            budget=budget - actual_cost,
            max_actions=1,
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
            question for question in question_plan.questions
            if question.criterion_id in option.covers_gap_ids
        )
        events.append(LearningDecisionEvent(
            len(events) + 1, "ACTION_SELECTED", option.action_id,
            (selected.rationale,),
        ))

        execution = execute_action(option, relevant_questions)
        if not isinstance(execution, LearningActionExecution):
            raise ValueError("action executor must return LearningActionExecution")
        observed = execution.observed
        observed.validate()
        for item in execution.assessments:
            item.validate()
        for item in execution.evidence_lineage:
            item.validate()
        if observed.action_id != option.action_id:
            raise ValueError("action executor returned a mismatched action ID")
        if not isinstance(execution.assessments, tuple) or not isinstance(execution.evidence_lineage, tuple):
            raise ValueError("execution assessments and evidence_lineage must be tuples")

        new_lineage_ids = {item.evidence_id for item in execution.evidence_lineage}
        if len(new_lineage_ids) != len(execution.evidence_lineage):
            raise ValueError("action execution contains duplicate evidence lineage IDs")
        if set(observed.evidence_ids) != new_lineage_ids:
            raise ValueError("observed evidence IDs must exactly match returned evidence lineage")
        for assessment in execution.assessments:
            if assessment.criterion_id not in option.covers_gap_ids:
                raise ValueError("action assessment references a gap the action did not cover")
            if not set(assessment.evidence_ids).issubset(set(observed.evidence_ids)):
                raise ValueError("action assessment references evidence not returned by the action")

        review = review_learning_action(
            PlannedLearningAction(
                action_id=option.action_id,
                expected_artifact_types=option.produces_artifact_types,
                planned_cost=option.cost,
            ),
            observed,
        )
        actual_cost += observed.actual_cost
        events.append(LearningDecisionEvent(
            len(events) + 1, "ACTION_REVIEWED", option.action_id,
            review.findings + (
                f"NEXT_STEP:{review.next_step}",
                "ARTIFACTS:" + ",".join(observed.actual_artifact_types),
                "EVIDENCE:" + ",".join(observed.evidence_ids),
                f"ACTUAL_COST:{observed.actual_cost}",
            ),
        ))

        if actual_cost > budget:
            stop_reason = "ACTUAL_COST_EXCEEDED_BUDGET"
        elif review.next_step != "ASSESS_EVIDENCE":
            stop_reason = review.next_step
        elif not execution.assessments:
            stop_reason = "NO_CRITERION_ASSESSMENTS_RETURNED"
        else:
            assessment_rows += execution.assessments
            lineage_rows += execution.evidence_lineage
            for gap_id in option.covers_gap_ids:
                artifacts_by_gap.setdefault(gap_id, set()).update(
                    observed.actual_artifact_types
                )
            diagnosis = diagnose_learning_gaps(
                task_id=task_id,
                criteria=criterion_rows,
                assessments=assessment_rows,
                evidence_lineage=lineage_rows,
            )
            events.append(LearningDecisionEvent(
                len(events) + 1, "GAPS_REASSESSED", option.action_id,
                tuple(f"{item.criterion_id}:{item.status}" for item in diagnosis.criteria),
            ))
            stop_reason = (
                "ALL_CRITERIA_SUPPORTED"
                if not diagnosis.gap_criterion_ids else "REPLAN_REQUIRED"
            )

        iterations.append(LearningDecisionIteration(
            question_plan, action_plan, option.action_id, review, diagnosis, execution,
        ))
        if stop_reason != "REPLAN_REQUIRED":
            break

    if not diagnosis.gap_criterion_ids:
        stop_reason = "ALL_CRITERIA_SUPPORTED"
    elif len(iterations) >= max_actions and stop_reason == "REPLAN_REQUIRED":
        stop_reason = "MAXIMUM_ACTION_COUNT_REACHED"
    elif actual_cost >= budget and stop_reason == "REPLAN_REQUIRED":
        stop_reason = "BUDGET_EXHAUSTED"

    return LearningDecisionCycleReport(
        task_id=task_id,
        initial_diagnosis=initial_diagnosis,
        final_diagnosis=diagnosis,
        iterations=tuple(iterations),
        events=tuple(events),
        planned_budget=budget,
        actual_cost=actual_cost,
        stop_reason=stop_reason,
        automatic_knowledge_acceptance=False,
    )
