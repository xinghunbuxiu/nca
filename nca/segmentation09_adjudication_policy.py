"""Budgeted, blind adjudication-query selection for SEGMENTATION-09.

Source agreement is evidence about disagreement, not a truth oracle.
Correlated sources are collapsed by group_id before scoring.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from math import isfinite
from typing import Any

_ADJUDICATION_QUESTION = (
    "Independently determine whether this expression is a valid unit under "
    "the task protocol. Return UNIT, NOT_UNIT, or UNSURE. Do not infer from "
    "other systems' answers."
)
_ALLOWED_RESPONSES = {"UNIT", "NOT_UNIT", "UNSURE"}
_ALLOWED_CALIBRATION = {"CALIBRATED", "UNCALIBRATED"}


def _require_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _require_nonnegative_number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be a non-negative finite number")
    number = float(value)
    if not isfinite(number) or number < 0:
        raise ValueError(f"{field} must be a non-negative finite number")
    return number


def _normalise_estimates(estimates: Mapping[str, Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    if not isinstance(estimates, Mapping):
        raise ValueError("estimates must be a mapping")

    normalised: dict[str, dict[str, Any]] = {}
    for source_id, estimate in estimates.items():
        _require_text(source_id, "source_id")
        if not isinstance(estimate, Mapping):
            raise ValueError(f"estimate for {source_id!r} must be a mapping")
        group_id = _require_text(estimate.get("group_id"), "group_id")
        count = estimate.get("calibration_count")
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError("calibration_count must be a non-negative integer")
        variance = _require_nonnegative_number(
            estimate.get("posterior_variance"), "posterior_variance"
        )
        status = estimate.get("calibration_status")
        if status not in _ALLOWED_CALIBRATION:
            raise ValueError("calibration_status must be CALIBRATED or UNCALIBRATED")
        normalised[source_id] = {
            "group_id": group_id,
            "calibration_count": count,
            "posterior_variance": variance,
            "calibration_status": status,
        }
    return normalised


def _normalise_rows(rows: Sequence[Mapping[str, Any]], estimates: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    if isinstance(rows, (str, bytes)) or not isinstance(rows, Sequence):
        raise ValueError("rows must be a sequence")

    normalised: list[dict[str, Any]] = []
    seen_targets: set[str] = set()
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError("each row must be a mapping")
        target_id = _require_text(row.get("target_id"), "target_id")
        context_id = _require_text(row.get("context_id"), "context_id")
        raw_text = _require_text(row.get("raw_text"), "raw_text")
        if target_id in seen_targets:
            raise ValueError(f"duplicate target_id: {target_id}")
        seen_targets.add(target_id)

        pattern = row.get("response_pattern")
        if not isinstance(pattern, Sequence) or isinstance(pattern, (str, bytes)) or not pattern:
            raise ValueError("response_pattern must be a non-empty sequence")

        responses: list[dict[str, str]] = []
        seen_sources: set[str] = set()
        for item in pattern:
            if not isinstance(item, Mapping):
                raise ValueError("each response_pattern item must be a mapping")
            source_id = _require_text(item.get("source_id"), "source_id")
            if source_id not in estimates:
                raise ValueError(f"unknown source_id: {source_id}")
            if source_id in seen_sources:
                raise ValueError(f"duplicate source_id in response_pattern: {source_id}")
            seen_sources.add(source_id)

            response = item.get("response")
            if response not in _ALLOWED_RESPONSES:
                raise ValueError("response must be UNIT, NOT_UNIT, or UNSURE")
            reported_status = item.get("calibration_status")
            if reported_status is not None and reported_status != estimates[source_id]["calibration_status"]:
                raise ValueError(
                    f"calibration_status mismatch for source_id {source_id}"
                )
            responses.append({"source_id": source_id, "response": response})

        normalised.append({
            "target_id": target_id,
            "context_id": context_id,
            "raw_text": raw_text,
            "response_pattern": responses,
        })
    return normalised


def _score(row: Mapping[str, Any], estimates: Mapping[str, Mapping[str, Any]]) -> dict[str, float]:
    # One independent vote per source group. If members of one correlated
    # group disagree internally, that group abstains rather than multiplying
    # its influence.
    grouped: dict[str, set[str]] = {}
    for item in row["response_pattern"]:
        estimate = estimates[item["source_id"]]
        grouped.setdefault(estimate["group_id"], set()).add(item["response"])

    independent_votes: list[str] = []
    reliability_values: list[float] = []
    for group_id, group_responses in grouped.items():
        if len(group_responses) == 1:
            vote = next(iter(group_responses))
        else:
            vote = "UNSURE"
        independent_votes.append(vote)

        members = [
            estimates[item["source_id"]]
            for item in row["response_pattern"]
            if estimates[item["source_id"]]["group_id"] == group_id
        ]
        # Group-level uncertainty uses one group estimate, not the number of
        # correlated replicas. The conservative maximum avoids overstating
        # confidence when group members carry different calibration records.
        group_variance = max(item["posterior_variance"] for item in members)
        group_count = min(item["calibration_count"] for item in members)
        uncalibrated = any(
            item["calibration_status"] == "UNCALIBRATED" for item in members
        )
        reliability_values.append(
            group_variance + 1.0 / (group_count + 1.0) + (1.0 if uncalibrated else 0.0)
        )

    decisive_votes = [vote for vote in independent_votes if vote != "UNSURE"]
    if len(decisive_votes) < 2:
        disagreement = 0.0
    else:
        pairs = len(decisive_votes) * (len(decisive_votes) - 1) / 2
        disagreements = sum(
            decisive_votes[i] != decisive_votes[j]
            for i in range(len(decisive_votes))
            for j in range(i + 1, len(decisive_votes))
        )
        disagreement = disagreements / pairs

    abstention_uncertainty = (
        sum(vote == "UNSURE" for vote in independent_votes)
        / len(independent_votes)
    )
    reliability_uncertainty = sum(reliability_values) / len(reliability_values)

    return {
        "disagreement": disagreement,
        "reliability_uncertainty": reliability_uncertainty,
        "abstention_uncertainty": abstention_uncertainty,
    }


def select_adjudication_queries(
    rows: Sequence[Mapping[str, Any]],
    estimates: Mapping[str, Mapping[str, Any]],
    *,
    budget: int,
    already_adjudicated: Sequence[str] = (),
    pending_ids: Sequence[str] = (),
) -> dict[str, Any]:
    """Select a blind, deterministic, context-diverse adjudication batch.

    Priority is the sum of three separately exposed signals: independent
    source disagreement, calibration/reliability uncertainty, and abstention.
    This is query prioritisation only. It never turns agreement into truth.
    At most one target per context is selected in a batch.
    """
    if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
        raise ValueError("budget must be a non-negative integer")
    for name, values in (
        ("already_adjudicated", already_adjudicated),
        ("pending_ids", pending_ids),
    ):
        if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
            raise ValueError(f"{name} must be a sequence of target IDs")
        if any(not isinstance(value, str) or not value.strip() for value in values):
            raise ValueError(f"{name} entries must be non-empty strings")

    source_estimates = _normalise_estimates(estimates)
    candidates = _normalise_rows(rows, source_estimates)
    excluded = set(already_adjudicated) | set(pending_ids)

    ranked: list[dict[str, Any]] = []
    for row in candidates:
        if row["target_id"] in excluded:
            continue
        components = _score(row, source_estimates)
        total = sum(components.values())
        ranked.append({
            **row,
            "score_components": components,
            "priority_score": total,
        })

    ranked.sort(key=lambda item: (-item["priority_score"], item["target_id"]))

    selected: list[dict[str, Any]] = []
    used_contexts: set[str] = set()
    for candidate in ranked:
        if len(selected) >= budget:
            break
        if candidate["context_id"] in used_contexts:
            continue
        used_contexts.add(candidate["context_id"])
        selected.append(candidate)

    packets = [
        {
            "inquiry_id": f"adjudication:{item['target_id']}",
            "target_id": item["target_id"],
            "raw_text": item["raw_text"],
            "question": _ADJUDICATION_QUESTION,
            "source_responses_hidden": True,
        }
        for item in selected
    ]

    return {
        "selected": selected,
        "selected_count": len(selected),
        "adjudicator_packets": packets,
        "source_agreement_treated_as_truth": False,
        "candidate_count": len(candidates),
        "eligible_count": sum(item["target_id"] not in excluded for item in candidates),
    }
