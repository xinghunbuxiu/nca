"""Prototype 122: diagnose feature stability, discrimination, and prediction value.

This is an experiment-only adapter. Track IDs are provenance from an upstream
tracker, not semantic category labels. Contexts, cues, predictions and outcomes
must be supplied as explicit observations; no hidden simulator state is read.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class FeatureObservation:
    observation_id: str
    track_id: str
    sequence: int
    context: str
    features: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in ("observation_id", "track_id", "context"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.sequence, int) or self.sequence < 0:
            raise ValueError("sequence must be a non-negative integer")
        if not self.features or any(not isinstance(x, str) or not x.strip() for x in self.features):
            raise ValueError("features must contain non-empty strings")
        if len(set(self.features)) != len(self.features):
            raise ValueError("features must be unique within an observation")


@dataclass(frozen=True)
class ActionPrediction:
    trial_id: str
    context: str
    action: str
    cue_features: tuple[str, ...]
    predicted_outcome: str
    observed_outcome: str

    def __post_init__(self) -> None:
        for name in ("trial_id", "context", "action", "predicted_outcome", "observed_outcome"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if any(not isinstance(x, str) or not x.strip() for x in self.cue_features):
            raise ValueError("cue_features must contain non-empty strings")
        if len(set(self.cue_features)) != len(self.cue_features):
            raise ValueError("cue_features must be unique")


@dataclass(frozen=True)
class FeatureDiagnostic:
    feature: str
    observed_track_count: int
    total_track_count: int
    track_coverage: float
    mean_context_coverage: float
    discriminability_index: float
    prediction_trial_count: int
    prediction_accuracy: float | None
    prediction_successes: int
    prediction_failures: int


@dataclass(frozen=True)
class FeatureValueReport:
    observation_count: int
    track_count: int
    context_count: int
    prediction_trial_count: int
    features: tuple[FeatureDiagnostic, ...]


def analyze_feature_value(
    observations: Iterable[FeatureObservation],
    predictions: Iterable[ActionPrediction] = (),
) -> FeatureValueReport:
    """Measure three distinct properties without declaring an essential feature.

    - mean_context_coverage: per-track fraction of supplied contexts in which
      the feature was observed, averaged only across tracks where it appeared.
    - discriminability_index: 1 - track_coverage; this is only a descriptive
      rarity proxy, not classification accuracy or category evidence.
    - prediction_accuracy: observed match rate for explicit prior predictions
      on trials where the feature was one of the supplied cues.

    Prediction records preserve failures. These statistics do not establish
    causal influence, independent evidence, or concept membership.
    """
    rows = tuple(observations)
    trials = tuple(predictions)
    if not rows:
        raise ValueError("at least one feature observation is required")
    if any(not isinstance(x, FeatureObservation) for x in rows):
        raise TypeError("observations must contain FeatureObservation values")
    if any(not isinstance(x, ActionPrediction) for x in trials):
        raise TypeError("predictions must contain ActionPrediction values")

    ids = [x.observation_id for x in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("observation IDs must be globally unique")
    trial_ids = [x.trial_id for x in trials]
    if len(set(trial_ids)) != len(trial_ids):
        raise ValueError("trial IDs must be unique")

    track_sequences: dict[str, list[int]] = defaultdict(list)
    track_contexts: dict[str, set[str]] = defaultdict(set)
    track_features: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    feature_tracks: dict[str, set[str]] = defaultdict(set)
    feature_contexts: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for row in rows:
        track_sequences[row.track_id].append(row.sequence)
        track_contexts[row.track_id].add(row.context)
        for feature in row.features:
            feature_tracks[feature].add(row.track_id)
            feature_contexts[feature][row.track_id].add(row.context)
            track_features[row.track_id][feature].add(row.context)
    for track_id, seqs in track_sequences.items():
        if seqs != sorted(seqs) or len(set(seqs)) != len(seqs):
            raise ValueError(f"sequences for track {track_id!r} must increase strictly")

    feature_trials: dict[str, list[bool]] = defaultdict(list)
    for trial in trials:
        for feature in trial.cue_features:
            feature_trials[feature].append(trial.predicted_outcome == trial.observed_outcome)

    total_tracks = len(track_sequences)
    all_contexts = {row.context for row in rows}
    diagnostics = []
    for feature in sorted(set(feature_tracks) | set(feature_trials)):
        tracks = feature_tracks.get(feature, set())
        coverage = len(tracks) / total_tracks
        context_ratios = [
            len(feature_contexts[feature][track_id]) / len(track_contexts[track_id])
            for track_id in sorted(tracks)
        ]
        outcomes = feature_trials.get(feature, [])
        successes = sum(outcomes)
        failures = len(outcomes) - successes
        diagnostics.append(FeatureDiagnostic(
            feature=feature,
            observed_track_count=len(tracks),
            total_track_count=total_tracks,
            track_coverage=coverage,
            mean_context_coverage=(sum(context_ratios) / len(context_ratios)) if context_ratios else 0.0,
            discriminability_index=1.0 - coverage,
            prediction_trial_count=len(outcomes),
            prediction_accuracy=(successes / len(outcomes)) if outcomes else None,
            prediction_successes=successes,
            prediction_failures=failures,
        ))
    return FeatureValueReport(
        observation_count=len(rows),
        track_count=total_tracks,
        context_count=len(all_contexts),
        prediction_trial_count=len(trials),
        features=tuple(diagnostics),
    )


def run_experiment() -> FeatureValueReport:
    """Controlled fixture: context-stable, context-variable, and predictive cues."""
    observations = (
        FeatureObservation("a1", "track-a", 1, "front", ("curved_outline", "red_surface")),
        FeatureObservation("a2", "track-a", 2, "side", ("curved_outline", "red_surface")),
        FeatureObservation("a3", "track-a", 3, "dim_light", ("curved_outline",)),
        FeatureObservation("b1", "track-b", 1, "front", ("curved_outline", "rough_surface")),
        FeatureObservation("b2", "track-b", 2, "side", ("curved_outline", "rough_surface")),
        FeatureObservation("b3", "track-b", 3, "dim_light", ("curved_outline",)),
        FeatureObservation("c1", "track-c", 1, "front", ("angular_outline", "blue_surface")),
        FeatureObservation("c2", "track-c", 2, "side", ("angular_outline", "blue_surface")),
        FeatureObservation("c3", "track-c", 3, "dim_light", ("angular_outline",)),
    )
    predictions = (
        ActionPrediction("p1", "table", "push", ("curved_outline",), "moves", "moves"),
        ActionPrediction("p2", "table", "push", ("curved_outline",), "moves", "moves"),
        ActionPrediction("p3", "soft_surface", "push", ("curved_outline",), "moves", "stays"),
        ActionPrediction("p4", "table", "push", ("rough_surface",), "moves", "moves"),
        ActionPrediction("p5", "soft_surface", "push", ("rough_surface",), "stays", "stays"),
    )
    return analyze_feature_value(observations, predictions)


if __name__ == "__main__":
    from dataclasses import asdict
    import json
    print(json.dumps(asdict(run_experiment()), ensure_ascii=False, indent=2))
