"""Prototype 123: localize prediction discrepancies without automatic belief revision."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable

@dataclass(frozen=True)
class PredictionTrial:
    trial_id: str
    predicted_context: str
    observed_context: str
    predicted_action: str
    observed_action: str
    predicted_cues: tuple[str, ...]
    observed_cues: tuple[str, ...]
    predicted_outcome: str
    observed_outcome: str

    def __post_init__(self):
        for name in ("trial_id", "predicted_context", "observed_context", "predicted_action", "observed_action", "predicted_outcome", "observed_outcome"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        for name in ("predicted_cues", "observed_cues"):
            values = getattr(self, name)
            if not isinstance(values, tuple):
                raise TypeError(f"{name} must be a tuple")
            if any(not isinstance(x, str) or not x.strip() for x in values):
                raise ValueError(f"{name} must contain non-empty strings")
            if len(set(values)) != len(values):
                raise ValueError(f"{name} must not contain duplicates")

@dataclass(frozen=True)
class PremiseDifference:
    dimension: str
    expected: tuple[str, ...]
    observed: tuple[str, ...]

@dataclass(frozen=True)
class DiscrepancyAssessment:
    trial_id: str
    outcome_matched: bool
    premise_differences: tuple[PremiseDifference, ...]
    status: str
    revision_warranted: bool
    interpretation: str

@dataclass(frozen=True)
class DiscrepancyReport:
    trial_count: int
    outcome_match_count: int
    outcome_mismatch_count: int
    premise_shift_count: int
    matched_premise_mismatch_count: int
    assessments: tuple[DiscrepancyAssessment, ...]

def _difference(dimension, expected, observed):
    if set(expected) == set(observed):
        return None
    return PremiseDifference(dimension, tuple(sorted(expected)), tuple(sorted(observed)))

def assess_prediction_discrepancies(trials: Iterable[PredictionTrial]) -> DiscrepancyReport:
    """Compare explicit premises; do not infer hidden causes or revise beliefs."""
    rows = tuple(trials)
    if not rows:
        raise ValueError("at least one prediction trial is required")
    if any(not isinstance(row, PredictionTrial) for row in rows):
        raise TypeError("trials must contain PredictionTrial values")
    ids = [row.trial_id for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("trial IDs must be unique")
    assessments = []
    for row in rows:
        differences = tuple(d for d in (
            _difference("context", (row.predicted_context,), (row.observed_context,)),
            _difference("action", (row.predicted_action,), (row.observed_action,)),
            _difference("cues", row.predicted_cues, row.observed_cues),
        ) if d is not None)
        matched = row.predicted_outcome == row.observed_outcome
        if matched and not differences:
            status = "outcome_match"
            interpretation = "Recorded premises and predicted outcome matched."
        elif matched:
            status = "premise_shift_outcome_match"
            interpretation = "Recorded premises changed, but the predicted outcome still occurred; this does not validate the changed premise."
        elif differences:
            status = "premise_shift_outcome_mismatch"
            interpretation = "Outcome differed while recorded premises also changed; cause cannot be localized from this record."
        else:
            status = "outcome_mismatch_under_matched_recorded_premises"
            interpretation = "Outcome differed despite matched recorded premises; the conditional prediction is challenged, but hidden or stochastic factors remain possible."
        assessments.append(DiscrepancyAssessment(row.trial_id, matched, differences, status, False, interpretation))
    return DiscrepancyReport(
        len(rows), sum(x.outcome_matched for x in assessments),
        sum(not x.outcome_matched for x in assessments),
        sum(bool(x.premise_differences) for x in assessments),
        sum(x.status == "outcome_mismatch_under_matched_recorded_premises" for x in assessments),
        tuple(assessments),
    )

def run_experiment():
    return assess_prediction_discrepancies((
        PredictionTrial("t1","table","table","push","push",("curved_outline",),("curved_outline",),"moves","moves"),
        PredictionTrial("t2","table","soft_surface","push","push",("curved_outline",),("curved_outline",),"moves","stays"),
        PredictionTrial("t3","table","table","push","lift",("curved_outline",),("curved_outline",),"moves","stays"),
        PredictionTrial("t4","table","table","push","push",("curved_outline",),("rough_surface",),"moves","stays"),
        PredictionTrial("t5","table","table","push","push",("curved_outline",),("curved_outline",),"moves","stays"),
    ))

if __name__ == "__main__":
    from dataclasses import asdict
    import json
    print(json.dumps(asdict(run_experiment()), ensure_ascii=False, indent=2))
