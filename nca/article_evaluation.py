"""Metrics for source-grounded article interpretation benchmark.

Scores model predictions against a small manually authored draft set. This is
an evaluation module, not an interpreter or a truth oracle.
"""
from __future__ import annotations

from typing import Any

FRAME_FIELDS = (
    "subject", "predicate", "object", "polarity", "modality", "conditions",
    "population_scope", "temporal_scope", "quantitative_qualifiers", "relation_kind",
)


class ArticleEvaluationError(ValueError):
    pass


def score_article_interpretation(cases: list[dict[str, Any]],
                                 predictions: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if not isinstance(cases, list) or not cases:
        raise ArticleEvaluationError("cases must be a non-empty list")
    by_id = {}
    for case in cases:
        if not isinstance(case, dict):
            raise ArticleEvaluationError("each case must be an object")
        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in by_id:
            raise ArticleEvaluationError("case IDs must be unique non-empty strings")
        article = case.get("article_text")
        start, end = case.get("evidence_start"), case.get("evidence_end")
        if not isinstance(article, str) or type(start) is not int or type(end) is not int:
            raise ArticleEvaluationError(f"{case_id}: invalid source or evidence offsets")
        if start < 0 or end <= start or end > len(article):
            raise ArticleEvaluationError(f"{case_id}: evidence offsets outside source")
        if article[start:end] != case.get("quote"):
            raise ArticleEvaluationError(f"{case_id}: gold evidence does not match source")
        frame = case.get("expected_frame")
        if not isinstance(frame, dict) or set(frame) != set(FRAME_FIELDS):
            raise ArticleEvaluationError(f"{case_id}: expected_frame fields are invalid")
        by_id[case_id] = case

    if not isinstance(predictions, dict) or set(predictions) != set(by_id):
        raise ArticleEvaluationError("prediction IDs must exactly match benchmark cases")

    attempted = 0
    abstentions = 0
    field_correct = {name: 0 for name in FRAME_FIELDS}
    field_total = {name: 0 for name in FRAME_FIELDS}
    exact_frames = 0
    exact_evidence = 0
    valid_evidence = 0
    covered_gold_evidence = 0
    per_phenomenon = {}
    for case_id, case in by_id.items():
        prediction = predictions[case_id]
        if not isinstance(prediction, dict) or set(prediction) != {
            "abstained", "frame", "evidence_start", "evidence_end"
        }:
            raise ArticleEvaluationError(f"{case_id}: invalid prediction shape")
        abstained = prediction["abstained"]
        if type(abstained) is not bool:
            raise ArticleEvaluationError(f"{case_id}: abstained must be boolean")
        phenomenon = case.get("phenomenon", "unspecified")
        bucket = per_phenomenon.setdefault(phenomenon, {"total": 0, "attempted": 0, "exact_frames": 0, "exact_evidence": 0, "covered_gold_evidence": 0})
        bucket["total"] += 1
        if abstained:
            abstentions += 1
            if prediction["frame"] is not None or prediction["evidence_start"] is not None or prediction["evidence_end"] is not None:
                raise ArticleEvaluationError(f"{case_id}: abstention must not include a frame or evidence offsets")
            continue

        attempted += 1
        bucket["attempted"] += 1
        frame = prediction["frame"]
        if not isinstance(frame, dict) or set(frame) != set(FRAME_FIELDS):
            raise ArticleEvaluationError(f"{case_id}: predicted frame fields are invalid")
        all_match = True
        for name in FRAME_FIELDS:
            field_total[name] += 1
            matched = frame[name] == case["expected_frame"][name]
            field_correct[name] += int(matched)
            all_match = all_match and matched
        exact_frames += int(all_match)
        bucket["exact_frames"] += int(all_match)

        start, end = prediction["evidence_start"], prediction["evidence_end"]
        if type(start) is not int or type(end) is not int or start < 0 or end <= start or end > len(case["article_text"]):
            continue
        if case["article_text"][start:end]:
            valid_evidence += 1
        if start <= case["evidence_start"] and end >= case["evidence_end"]:
            covered_gold_evidence += 1
            bucket["covered_gold_evidence"] += 1
        if start == case["evidence_start"] and end == case["evidence_end"]:
            exact_evidence += 1
            bucket["exact_evidence"] += 1

    total = len(by_id)
    field_accuracy = {
        name: field_correct[name] / field_total[name] if field_total[name] else 0.0
        for name in FRAME_FIELDS
    }
    return {
        "benchmark_size": total,
        "attempted": attempted,
        "coverage": attempted / total,
        "abstention_rate": abstentions / total,
        "frame_field_accuracy": (
            sum(field_correct.values()) / sum(field_total.values()) if sum(field_total.values()) else 0.0
        ),
        "per_field_accuracy": field_accuracy,
        "exact_frame_accuracy_on_attempted": exact_frames / attempted if attempted else 0.0,
        "exact_frame_accuracy_over_all_cases": exact_frames / total,
        "exact_evidence_match_rate_on_attempted": exact_evidence / attempted if attempted else 0.0,
        "exact_evidence_match_rate_over_all_cases": exact_evidence / total,
        "gold_evidence_coverage_rate_on_attempted": covered_gold_evidence / attempted if attempted else 0.0,
        "gold_evidence_coverage_rate_over_all_cases": covered_gold_evidence / total,
        "per_phenomenon": {
            name: {
                "total": values["total"],
                "coverage": values["attempted"] / values["total"],
                "exact_frame_accuracy_on_attempted": values["exact_frames"] / values["attempted"] if values["attempted"] else 0.0,
                "exact_frame_accuracy_over_all_cases": values["exact_frames"] / values["total"],
                "exact_evidence_match_rate_over_all_cases": values["exact_evidence"] / values["total"],
                "gold_evidence_coverage_rate_over_all_cases": values["covered_gold_evidence"] / values["total"],
            }
            for name, values in sorted(per_phenomenon.items())
        },
        "valid_evidence_rate_on_attempted": valid_evidence / attempted if attempted else 0.0,
        "limitations": [
            "This six-case draft is too small for general capability claims.",
            "Gold annotations require independent review before qualification use.",
            "Do not expose benchmark cases to the model being evaluated; otherwise the run is not blind.",
            "Agreement with annotations is not proof that a claim is true.",
        ],
    }
