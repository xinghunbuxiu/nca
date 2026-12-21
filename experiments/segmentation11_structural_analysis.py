"""Length-stratified summaries for SEGMENTATION-11 structural diagnostics."""
from __future__ import annotations

from experiments.segmentation11_generator_adapter import SCHEMA

_BUCKETS = ("1-8", "9-16", "17-32", "33+")
_STATUSES = ("BOTH_NO_PROPOSAL", "EXACT_INVENTORY_MATCH", "PARTIAL_INVENTORY_OVERLAP", "DISJOINT_INVENTORIES")


def _length_bucket(length: int) -> str:
    if type(length) is not int or length <= 0:
        raise ValueError("target length must be a positive integer")
    if length <= 8:
        return "1-8"
    if length <= 16:
        return "9-16"
    if length <= 32:
        return "17-32"
    return "33+"


def summarize_structural_strata(diagnostic: dict) -> dict:
    """Cross-tab inventory disagreement and candidate geometry by target length."""
    if not isinstance(diagnostic, dict) or diagnostic.get("schema") != SCHEMA:
        raise ValueError("unsupported SEG-11 generator diagnostic schema")
    comparison = diagnostic.get("comparison")
    targets = diagnostic.get("target_texts")
    methods = diagnostic.get("methods")
    if not isinstance(comparison, dict) or not isinstance(targets, dict):
        raise ValueError("diagnostic is missing comparison or target_texts")
    if not isinstance(methods, list) or len(methods) != 2:
        raise ValueError("diagnostic must contain exactly two method records")
    profiles = comparison.get("per_target_span_diagnostics")
    if not isinstance(profiles, dict) or set(profiles) != set(targets):
        raise ValueError("per-target profiles must exactly cover target_texts")

    status_by_length = {b: {s: 0 for s in _STATUSES} for b in _BUCKETS}
    diff_by_length = {b: {"target_count": 0, "symmetric_difference_span_count": 0} for b in _BUCKETS}
    method_summaries = {}
    density_sums = {}
    for method_name in ("method_a", "method_b"):
        method_summaries[method_name] = {
            b: {"target_count": 0, "targets_with_proposals": 0, "span_count": 0,
                "mean_spans_per_100_code_points": 0.0, "overlapping_pairs": 0,
                "nested_pairs": 0, "crossing_pairs": 0, "mean_overlap_pairs_per_target": 0.0}
            for b in _BUCKETS
        }
        density_sums[method_name] = {b: 0.0 for b in _BUCKETS}

    for target_id, text in targets.items():
        if not isinstance(text, str) or not text:
            raise ValueError("target text must be a non-empty string")
        profile = profiles[target_id]
        if not isinstance(profile, dict):
            raise ValueError("per-target profile must be an object")
        bucket = _length_bucket(len(text))
        status = profile.get("inventory_comparison_status")
        if status not in _STATUSES:
            raise ValueError("unknown inventory comparison status")
        status_by_length[bucket][status] += 1
        diff_by_length[bucket]["target_count"] += 1
        difference_count = profile.get("symmetric_difference_span_count")
        if type(difference_count) is not int or difference_count < 0:
            raise ValueError("symmetric difference count must be a non-negative integer")
        diff_by_length[bucket]["symmetric_difference_span_count"] += difference_count

        for method_name, count_key, density_key, relation_key in (
            ("method_a", "method_a_span_count", "method_a_spans_per_100_code_points", "method_a_span_relations"),
            ("method_b", "method_b_span_count", "method_b_spans_per_100_code_points", "method_b_span_relations"),
        ):
            count = profile.get(count_key)
            density = profile.get(density_key)
            relations = profile.get(relation_key)
            if type(count) is not int or count < 0:
                raise ValueError("span count must be a non-negative integer")
            if not isinstance(density, (int, float)) or density < 0:
                raise ValueError("span density must be non-negative")
            if not isinstance(relations, dict):
                raise ValueError("span relation profile must be an object")
            row = method_summaries[method_name][bucket]
            row["target_count"] += 1
            row["targets_with_proposals"] += int(count > 0)
            row["span_count"] += count
            density_sums[method_name][bucket] += density
            for relation in ("overlapping_pairs", "nested_pairs", "crossing_pairs"):
                value = relations.get(relation)
                if type(value) is not int or value < 0:
                    raise ValueError("relation counts must be non-negative integers")
                row[relation] += value

    for method_name, buckets in method_summaries.items():
        for bucket, row in buckets.items():
            n = row["target_count"]
            row["mean_spans_per_100_code_points"] = density_sums[method_name][bucket] / n if n else 0.0
            row["mean_overlap_pairs_per_target"] = row["overlapping_pairs"] / n if n else 0.0

    total_difference = sum(row["symmetric_difference_span_count"] for row in diff_by_length.values())
    for row in diff_by_length.values():
        row["share_of_all_symmetric_difference_spans"] = (
            row["symmetric_difference_span_count"] / total_difference if total_difference else None
        )

    return {
        "schema": "NCA-SEG11-STRUCTURAL-STRATA-SUMMARY-01",
        "input_manifest_sha256": diagnostic.get("input_manifest_sha256"),
        "target_count": len(targets),
        "target_length_by_inventory_status": status_by_length,
        "method_geometry_by_target_length": method_summaries,
        "inventory_difference_by_target_length": diff_by_length,
        "interpretation": "DESCRIPTIVE_DEVELOPMENT_DIAGNOSTIC_ONLY; no correctness, accuracy, or winner claim",
        "synthetic_or_development_data_warning": True,
        "linguistic_correctness_established": False,
        "method_superiority_established": False,
    }
