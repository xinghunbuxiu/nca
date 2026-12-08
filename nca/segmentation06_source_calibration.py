"""SEGMENTATION-06: source reliability calibration, isolated from target evidence.

This module estimates per-source response accuracy from independently adjudicated
calibration records only. It does not consume unlabelled target responses and
does not aggregate target votes into linguistic decisions.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from typing import Iterable


@dataclass(frozen=True)
class CalibrationRecord:
    record_id: str
    source_id: str
    predicted: str
    adjudicated: str


def estimate_source_reliability(
    records: Iterable[CalibrationRecord],
    source_groups: dict[str, str],
    *,
    alpha_prior: float = 1.0,
    beta_prior: float = 1.0,
) -> dict:
    """Return Beta posterior summaries from adjudicated calibration records.

    A normal approximation to the posterior's central 95% interval is reported
    as an uncertainty band, explicitly not as an exact credible interval.
    Sources sharing a group are marked correlated and must not be multiplied
    as conditionally independent evidence.
    """
    if (isinstance(alpha_prior, bool) or isinstance(beta_prior, bool)
            or not isinstance(alpha_prior, (int, float))
            or not isinstance(beta_prior, (int, float))
            or alpha_prior <= 0 or beta_prior <= 0):
        raise ValueError("Beta prior parameters must be positive numbers")
    if not isinstance(source_groups, dict) or not source_groups:
        raise ValueError("source_groups must be a non-empty source-to-group mapping")
    if any(not isinstance(s, str) or not s or not isinstance(g, str) or not g
           for s, g in source_groups.items()):
        raise ValueError("source and group IDs must be non-empty strings")

    seen_ids: set[str] = set()
    counts = {source: [0, 0] for source in source_groups}
    for record in records:
        if not isinstance(record, CalibrationRecord):
            raise ValueError("calibration records must be CalibrationRecord")
        if not record.record_id or record.record_id in seen_ids:
            raise ValueError("calibration record IDs must be non-empty and unique")
        seen_ids.add(record.record_id)
        if record.source_id not in source_groups:
            raise ValueError("unknown calibration source")
        if not isinstance(record.predicted, str) or not record.predicted:
            raise ValueError("predicted response must be non-empty")
        if not isinstance(record.adjudicated, str) or not record.adjudicated:
            raise ValueError("adjudicated answer must be non-empty")
        counts[record.source_id][0 if record.predicted == record.adjudicated else 1] += 1

    group_sizes: dict[str, int] = {}
    for group in source_groups.values():
        group_sizes[group] = group_sizes.get(group, 0) + 1

    estimates = {}
    for source, (correct, incorrect) in counts.items():
        a = float(alpha_prior) + correct
        b = float(beta_prior) + incorrect
        total = a + b
        mean = a / total
        variance = (a * b) / (total * total * (total + 1.0))
        radius = 1.96 * sqrt(variance)
        group = source_groups[source]
        estimates[source] = {
            "source_id": source,
            "group_id": group,
            "calibration_count": correct + incorrect,
            "correct_count": correct,
            "incorrect_count": incorrect,
            "posterior_alpha": a,
            "posterior_beta": b,
            "posterior_mean": mean,
            "posterior_variance": variance,
            "normal_approx_95_interval": [max(0.0, mean-radius), min(1.0, mean+radius)],
            "calibration_status": "CALIBRATED" if correct + incorrect else "UNCALIBRATED",
            "dependence_status": "SHARED_CORRELATION_GROUP" if group_sizes[group] > 1 else "GROUP_UNIQUE_NOT_PROOF_OF_INDEPENDENCE",
        }
    return {
        "schema_version": 1,
        "method": "BETA_BINOMIAL_PER_SOURCE",
        "prior": {"alpha": float(alpha_prior), "beta": float(beta_prior)},
        "interval_method": "NORMAL_APPROXIMATION_NOT_EXACT_CREDIBLE_INTERVAL",
        "target_evidence_used": False,
        "source_estimates": estimates,
        "group_sizes": group_sizes,
        "aggregation_warning": "Do not multiply likelihoods for sources in the same correlation group; unique group IDs do not prove independence.",
    }
