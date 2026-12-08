"""Evaluation metrics for the annotated claim-comparison benchmark.

This module scores supplied predictions. It does not interpret text or produce
semantic decisions.
"""
from __future__ import annotations

from collections import Counter
from typing import Any

RELATIONS = ("SUPPORTS", "CONTRADICTS", "REFINES", "UNRELATED", "UNCERTAIN")
SUBSTANTIVE = {"SUPPORTS", "CONTRADICTS", "REFINES"}


class ComparisonEvaluationError(ValueError):
    pass


def score_comparison_benchmark(
    cases: list[dict[str, Any]],
    predictions: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Score one prediction per benchmark case, including evidence grounding."""
    if not isinstance(cases, list) or not cases:
        raise ComparisonEvaluationError("cases must be a non-empty list")
    if not isinstance(predictions, dict):
        raise ComparisonEvaluationError("predictions must be an object keyed by case ID")

    case_by_id: dict[str, dict] = {}
    for case in cases:
        if not isinstance(case, dict):
            raise ComparisonEvaluationError("each benchmark case must be an object")
        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in case_by_id:
            raise ComparisonEvaluationError("benchmark case IDs must be unique non-empty strings")
        if case.get("expected_relation") not in RELATIONS:
            raise ComparisonEvaluationError(f"{case_id}: invalid expected relation")
        for key in ("older_evidence_ref", "newer_evidence_ref"):
            if not isinstance(case.get(key), str) or not case[key].strip():
                raise ComparisonEvaluationError(f"{case_id}: {key} is required")
        case_by_id[case_id] = case

    if set(predictions) != set(case_by_id):
        missing = sorted(set(case_by_id) - set(predictions))
        extra = sorted(set(predictions) - set(case_by_id))
        raise ComparisonEvaluationError(
            f"prediction IDs must exactly match benchmark cases; missing={missing}, extra={extra}"
        )

    confusion = {actual: {predicted: 0 for predicted in RELATIONS} for actual in RELATIONS}
    per_relation_counts = {
        label: {"tp": 0, "fp": 0, "fn": 0, "support": 0}
        for label in RELATIONS
    }
    evidence_selected = 0
    evidence_grounded = 0
    substantive_predictions = 0
    two_sided_grounded = 0
    for case_id, case in case_by_id.items():
        prediction = predictions[case_id]
        if not isinstance(prediction, dict) or set(prediction) != {"relation", "evidence_refs"}:
            raise ComparisonEvaluationError(f"{case_id}: prediction requires relation and evidence_refs")
        predicted = prediction["relation"]
        if predicted not in RELATIONS:
            raise ComparisonEvaluationError(f"{case_id}: unsupported predicted relation")
        refs = prediction["evidence_refs"]
        if not isinstance(refs, list) or any(not isinstance(ref, str) or not ref for ref in refs):
            raise ComparisonEvaluationError(f"{case_id}: evidence_refs must be an array of non-empty strings")
        if len(refs) != len(set(refs)):
            raise ComparisonEvaluationError(f"{case_id}: duplicate evidence references")

        actual = case["expected_relation"]
        confusion[actual][predicted] += 1
        for label in RELATIONS:
            if actual == label:
                per_relation_counts[label]["support"] += 1
            if actual == label and predicted == label:
                per_relation_counts[label]["tp"] += 1
            elif actual != label and predicted == label:
                per_relation_counts[label]["fp"] += 1
            elif actual == label and predicted != label:
                per_relation_counts[label]["fn"] += 1

        allowed = {case["older_evidence_ref"], case["newer_evidence_ref"]}
        evidence_selected += len(refs)
        evidence_grounded += sum(ref in allowed for ref in refs)
        if predicted in SUBSTANTIVE:
            substantive_predictions += 1
            if case["older_evidence_ref"] in refs and case["newer_evidence_ref"] in refs:
                two_sided_grounded += 1

    per_relation = {}
    f1_values = []
    for label, counts in per_relation_counts.items():
        precision = counts["tp"] / (counts["tp"] + counts["fp"]) if counts["tp"] + counts["fp"] else 0.0
        recall = counts["tp"] / (counts["tp"] + counts["fn"]) if counts["tp"] + counts["fn"] else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        f1_values.append(f1)
        per_relation[label] = {**counts, "precision": precision, "recall": recall, "f1": f1}

    total = len(case_by_id)
    correct = sum(confusion[label][label] for label in RELATIONS)
    return {
        "benchmark_size": total,
        "correct": correct,
        "accuracy": correct / total,
        "macro_f1": sum(f1_values) / len(f1_values),
        "abstention_rate": sum(
            1 for item in predictions.values() if item["relation"] == "UNCERTAIN"
        ) / total,
        "per_relation": per_relation,
        "confusion_matrix": confusion,
        "evidence_precision": evidence_grounded / evidence_selected if evidence_selected else 0.0,
        "evidence_two_sided_coverage": (
            two_sided_grounded / substantive_predictions if substantive_predictions else 0.0
        ),
        "substantive_prediction_count": substantive_predictions,
        "limitations": [
            "Benchmark labels are manually authored and require independent review.",
            "Scores measure agreement with this finite benchmark, not general language understanding.",
            "Evidence references in the starter benchmark are identifiers for annotated source slots, not proof of source quality or independence.",
        ],
    }
