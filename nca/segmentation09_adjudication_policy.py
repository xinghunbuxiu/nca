"""SEGMENTATION-09: budgeted, blind independent-adjudication query policy.

This policy ranks which target observations should be independently adjudicated.
It never sees target gold and never treats source agreement as truth.
The score is an explicit heuristic baseline, not an optimal value-of-information
estimator or a learned policy.
"""
from __future__ import annotations

from collections import Counter
from math import sqrt
from typing import Mapping, Sequence


def _validate_estimates(estimates: Mapping) -> None:
    if not isinstance(estimates, Mapping) or not estimates:
        raise ValueError("source_estimates must be a non-empty mapping")
    for source, estimate in estimates.items():
        if not isinstance(source, str) or not source or not isinstance(estimate, Mapping):
            raise ValueError("invalid source estimate")
        if not isinstance(estimate.get("group_id"), str) or not estimate["group_id"]:
            raise ValueError("source estimate requires group_id")
        count = estimate.get("calibration_count")
        variance = estimate.get("posterior_variance")
        status = estimate.get("calibration_status")
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError("invalid calibration_count")
        if isinstance(variance, bool) or not isinstance(variance, (int, float)) or not 0 <= variance <= 0.25:
            raise ValueError("invalid posterior_variance")
        if status not in {"CALIBRATED", "UNCALIBRATED"}:
            raise ValueError("invalid calibration_status")


def select_from_target_worker_output(
    public_target_observations: Sequence[Mapping],
    target_worker_result: Mapping,
    source_estimates: Mapping,
    *,
    budget: int,
    already_adjudicated: Sequence[str] = (),
    pending_ids: Sequence[str] = (),
    max_per_context: int = 1,
) -> dict:
    """Join raw public text to SEGMENTATION-07 worker response patterns by ID."""
    if not isinstance(target_worker_result, Mapping) or not isinstance(target_worker_result.get("observations"), list):
        raise ValueError("invalid SEGMENTATION-07 target worker result")
    raw_by_id = {}
    for row in public_target_observations:
        if not isinstance(row, Mapping) or set(row) != {"target_id", "context_id", "raw_text"}:
            raise ValueError("invalid public target observation")
        target_id = row["target_id"]
        if not isinstance(target_id, str) or not target_id or target_id in raw_by_id:
            raise ValueError("invalid or duplicate public target ID")
        raw_by_id[target_id] = row
    worker_by_id = {}
    for row in target_worker_result["observations"]:
        if not isinstance(row, Mapping) or set(row) != {"target_id", "context_id", "response_pattern", "status"}:
            raise ValueError("invalid target worker observation")
        target_id = row["target_id"]
        if not isinstance(target_id, str) or not target_id or target_id in worker_by_id:
            raise ValueError("invalid or duplicate target worker ID")
        worker_by_id[target_id] = row
    if set(raw_by_id) != set(worker_by_id):
        raise ValueError("public target and target worker IDs do not match")
    joined = []
    for target_id in sorted(raw_by_id):
        raw, worker = raw_by_id[target_id], worker_by_id[target_id]
        if raw["context_id"] != worker["context_id"]:
            raise ValueError("target context mismatch")
        joined.append({
            "target_id": target_id,
            "context_id": raw["context_id"],
            "raw_text": raw["raw_text"],
            "response_pattern": worker["response_pattern"],
        })
    return select_adjudication_queries(
        joined, source_estimates, budget=budget,
        already_adjudicated=already_adjudicated, pending_ids=pending_ids,
        max_per_context=max_per_context,
    )

def select_adjudication_queries(
    target_observations: Sequence[Mapping],
    source_estimates: Mapping,
    *,
    budget: int,
    already_adjudicated: Sequence[str] = (),
    pending_ids: Sequence[str] = (),
    max_per_context: int = 1,
) -> dict:
    """Select a deterministic batch for blind independent adjudication.

    Score components:
      disagreement: 1 - largest determinate-answer share;
      unsure_rate: fraction of UNSURE source responses;
      reliability_uncertainty: mean posterior standard deviation across
        distinct correlation groups represented in the observation;
      uncalibrated_rate: fraction of represented sources without calibration.

    The score is the unweighted sum of these four bounded components. This is
    a transparent triage heuristic, not a probability of error or expected
    information gain. Correlated sources contribute only once to uncertainty.
    """
    _validate_estimates(source_estimates)
    if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
        raise ValueError("budget must be a non-negative integer")
    if isinstance(max_per_context, bool) or not isinstance(max_per_context, int) or max_per_context < 1:
        raise ValueError("max_per_context must be a positive integer")
    blocked = set(already_adjudicated) | set(pending_ids)
    if any(not isinstance(x, str) or not x for x in blocked):
        raise ValueError("blocked IDs must be non-empty strings")

    seen_ids: set[str] = set()
    candidates = []
    for row in target_observations:
        if not isinstance(row, Mapping) or set(row) != {"target_id", "context_id", "raw_text", "response_pattern"}:
            raise ValueError("invalid target observation schema")
        target_id, context_id, raw_text = row["target_id"], row["context_id"], row["raw_text"]
        if not all(isinstance(x, str) and x for x in (target_id, context_id, raw_text)):
            raise ValueError("target identifiers and raw_text must be non-empty strings")
        if target_id in seen_ids:
            raise ValueError("duplicate target_id")
        seen_ids.add(target_id)
        if target_id in blocked:
            continue
        pattern = row["response_pattern"]
        if not isinstance(pattern, list) or not pattern:
            raise ValueError("response_pattern must be a non-empty list")
        sources = set()
        answers = []
        groups = {}
        uncalibrated = 0
        for response in pattern:
            if not isinstance(response, Mapping) or set(response) not in (
                {"source_id", "response"},
                {"source_id", "response", "calibration_status"},
            ):
                raise ValueError("invalid response pattern item")
            source, answer = response["source_id"], response["response"]
            if source not in source_estimates or source in sources:
                raise ValueError("unknown or duplicate source in response pattern")
            if answer not in {"UNIT", "NOT_UNIT", "UNSURE"}:
                raise ValueError("invalid source response")
            sources.add(source)
            estimate = source_estimates[source]
            if ("calibration_status" in response
                    and response["calibration_status"] != estimate["calibration_status"]):
                raise ValueError("response calibration_status disagrees with source estimate")
            groups.setdefault(estimate["group_id"], estimate["posterior_variance"])
            if estimate["calibration_status"] == "UNCALIBRATED":
                uncalibrated += 1
            if answer != "UNSURE":
                answers.append(answer)

        counts = Counter(answers)
        disagreement = 0.0 if not answers else 1.0 - max(counts.values()) / len(answers)
        unsure_rate = sum(1 for x in pattern if x["response"] == "UNSURE") / len(pattern)
        reliability_uncertainty = sum(sqrt(v) for v in groups.values()) / len(groups)
        uncalibrated_rate = uncalibrated / len(pattern)
        components = {
            "disagreement": disagreement,
            "unsure_rate": unsure_rate,
            "reliability_uncertainty": reliability_uncertainty,
            "uncalibrated_rate": uncalibrated_rate,
        }
        score = sum(components.values())
        candidates.append({
            "target_id": target_id,
            "context_id": context_id,
            "raw_text": raw_text,
            "score": score,
            "score_components": components,
            "reason_codes": [
                name.upper() for name, value in components.items() if value > 0
            ] or ["NO_CURRENT_UNCERTAINTY_SIGNAL"],
        })

    # Deterministic ordering; context cap enforces diversity in a batch.
    candidates.sort(key=lambda x: (-x["score"], x["target_id"]))
    selected = []
    context_counts = {}
    for candidate in candidates:
        if len(selected) >= budget:
            break
        if context_counts.get(candidate["context_id"], 0) >= max_per_context:
            continue
        context_counts[candidate["context_id"]] = context_counts.get(candidate["context_id"], 0) + 1
        selected.append(candidate)

    # Blind adjudicator packet: raw material and task prompt only. No source IDs,
    # responses, reliability estimates, score, or reason codes are disclosed.
    packets = [{
        "inquiry_id": f"seg09:{item['target_id']}",
        "target_id": item["target_id"],
        "raw_text": item["raw_text"],
        "question": "Independently determine whether this expression is a valid unit under the task protocol. Return UNIT, NOT_UNIT, or UNSURE. Do not infer from other systems' answers.",
        "source_responses_hidden": True,
    } for item in selected]
    return {
        "schema_version": 1,
        "policy": "BUDGETED_BLIND_ADJUDICATION_HEURISTIC_V1",
        "budget": budget,
        "selected_count": len(selected),
        "selected": selected,
        "adjudicator_packets": packets,
        "selection_is_probability_of_error": False,
        "score_is_expected_information_gain": False,
        "source_agreement_treated_as_truth": False,
        "target_gold_used": False,
    }
