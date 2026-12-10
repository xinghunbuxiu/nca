"""Select bounded learning actions from explicit gap requirements and capabilities.

This module does not infer what a gap means or whether an action will really
produce its declared artifact. It makes those assumptions explicit, checks
permissions and budget, and selects by marginal requirement coverage per cost.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class LearningGapRequirement:
    gap_id: str
    required_artifact_types: tuple[str, ...]
    priority: int = 1
    existing_artifact_types: tuple[str, ...] = ()

    def validate(self) -> None:
        _required(self.gap_id, "gap_id")
        _unique_nonempty(self.required_artifact_types, "required_artifact_types", allow_empty=False)
        _unique_nonempty(self.existing_artifact_types, "existing_artifact_types", allow_empty=True)
        if type(self.priority) is not int or self.priority < 1:
            raise ValueError("priority must be a positive integer")
        if not set(self.existing_artifact_types).issubset(self.required_artifact_types):
            raise ValueError("existing artifact types must be required by the gap")


@dataclass(frozen=True)
class LearningActionOption:
    action_id: str
    covers_gap_ids: tuple[str, ...]
    produces_artifact_types: tuple[str, ...]
    cost: int
    required_permissions: tuple[str, ...]
    fingerprint: str

    def validate(self) -> None:
        _required(self.action_id, "action_id")
        _required(self.fingerprint, "fingerprint")
        _unique_nonempty(self.covers_gap_ids, "covers_gap_ids", allow_empty=False)
        _unique_nonempty(self.produces_artifact_types, "produces_artifact_types", allow_empty=False)
        _unique_nonempty(self.required_permissions, "required_permissions", allow_empty=True)
        if type(self.cost) is not int or self.cost < 1:
            raise ValueError("action cost must be a positive integer")


@dataclass(frozen=True)
class SelectedLearningAction:
    action_id: str
    marginal_value: int
    cost: int
    value_per_cost: float
    newly_covered_requirements: tuple[tuple[str, str], ...]
    rationale: str


@dataclass(frozen=True)
class RejectedLearningAction:
    action_id: str
    reason: str


@dataclass(frozen=True)
class LearningActionPlan:
    selected_actions: tuple[SelectedLearningAction, ...]
    rejected_actions: tuple[RejectedLearningAction, ...]
    uncovered_requirements: tuple[tuple[str, str], ...]
    budget: int
    budget_spent: int
    stop_reason: str


def select_learning_actions(
    *,
    gaps: Iterable[LearningGapRequirement],
    actions: Iterable[LearningActionOption],
    available_permissions: Iterable[str],
    budget: int,
    max_actions: int,
) -> LearningActionPlan:
    """Greedily maximize weighted, previously-uncovered requirement coverage."""
    if type(budget) is not int or budget < 0:
        raise ValueError("budget must be a non-negative integer")
    if type(max_actions) is not int or max_actions < 0:
        raise ValueError("max_actions must be a non-negative integer")
    gap_rows, action_rows = tuple(gaps), tuple(actions)
    permissions = _permission_set(available_permissions)
    gap_map = {}
    for gap in gap_rows:
        gap.validate()
        if gap.gap_id in gap_map:
            raise ValueError("gap IDs must be unique")
        gap_map[gap.gap_id] = gap
    action_ids, fingerprints = set(), set()
    for action in action_rows:
        action.validate()
        if action.action_id in action_ids:
            raise ValueError("action IDs must be unique")
        action_ids.add(action.action_id)
        if action.fingerprint in fingerprints:
            raise ValueError("action fingerprints must be unique")
        fingerprints.add(action.fingerprint)
        if set(action.covers_gap_ids) - gap_map.keys():
            raise ValueError("action references an unknown gap")

    remaining = {
        gap_id: set(gap.required_artifact_types) - set(gap.existing_artifact_types)
        for gap_id, gap in gap_map.items()
    }
    pending = {action.action_id: action for action in action_rows}
    selected = []
    rejected = []
    spent = 0

    # Permission failures are permanent for this planning request.
    for action in action_rows:
        missing = set(action.required_permissions) - permissions
        if missing:
            rejected.append(RejectedLearningAction(
                action.action_id,
                "missing permissions: " + ", ".join(sorted(missing)),
            ))
            pending.pop(action.action_id)

    while pending and len(selected) < max_actions:
        ranked = []
        without_contribution = []
        for action in pending.values():
            contribution = []
            value = 0
            for gap_id in action.covers_gap_ids:
                gap = gap_map[gap_id]
                for artifact_type in action.produces_artifact_types:
                    if artifact_type in remaining[gap_id]:
                        contribution.append((gap_id, artifact_type))
                        value += gap.priority
            if contribution:
                ranked.append((value / action.cost, value, action.action_id, action, tuple(sorted(contribution))))
            else:
                without_contribution.append(action.action_id)
        for action_id in without_contribution:
            rejected.append(RejectedLearningAction(action_id, "no uncovered requirement contribution"))
            pending.pop(action_id)
        if not ranked:
            break
        affordable = [item for item in ranked if spent + item[3].cost <= budget]
        if not affordable:
            rejected.extend(
                RejectedLearningAction(action.action_id, "remaining budget cannot fund this action")
                for action in pending.values()
            )
            pending.clear()
            break
        affordable.sort(key=lambda item: (-item[0], -item[1], item[2]))
        ratio, value, _, chosen, contribution = affordable[0]
        selected.append(SelectedLearningAction(
            action_id=chosen.action_id,
            marginal_value=value,
            cost=chosen.cost,
            value_per_cost=ratio,
            newly_covered_requirements=contribution,
            rationale=(
                f"Adds {len(contribution)} previously uncovered requirement(s) "
                f"with priority-weighted value {value} at cost {chosen.cost}."
            ),
        ))
        spent += chosen.cost
        for gap_id, artifact_type in contribution:
            remaining[gap_id].remove(artifact_type)
        pending.pop(chosen.action_id)

    if pending:
        reason = "maximum action count reached" if len(selected) >= max_actions else "no useful eligible action remains"
        rejected.extend(RejectedLearningAction(action.action_id, reason) for action in pending.values())
    uncovered = tuple(sorted(
        (gap_id, artifact_type)
        for gap_id, artifact_types in remaining.items()
        for artifact_type in artifact_types
    ))
    if not uncovered:
        stop_reason = "all declared requirements covered by selected actions or existing artifacts"
    elif spent >= budget:
        stop_reason = "budget exhausted with unresolved requirements"
    elif len(selected) >= max_actions:
        stop_reason = "maximum action count reached with unresolved requirements"
    else:
        stop_reason = "remaining budget cannot fund any eligible action" if any(item.reason == "remaining budget cannot fund this action" for item in rejected) else "no eligible action can cover the remaining requirements"
    return LearningActionPlan(
        selected_actions=tuple(selected),
        rejected_actions=tuple(rejected),
        uncovered_requirements=uncovered,
        budget=budget,
        budget_spent=spent,
        stop_reason=stop_reason,
    )


def _required(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


def _unique_nonempty(values: tuple[str, ...], field: str, *, allow_empty: bool) -> None:
    if not isinstance(values, tuple):
        raise ValueError(f"{field} must be a tuple")
    if not allow_empty and not values:
        raise ValueError(f"{field} must not be empty")
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError(f"{field} must contain non-empty strings")
    if len(set(values)) != len(values):
        raise ValueError(f"{field} must not contain duplicates")


def _permission_set(values: Iterable[str]) -> set[str]:
    result = set()
    for value in values:
        _required(value, "permission")
        if value in result:
            raise ValueError("available permissions must be unique")
        result.add(value)
    return result
