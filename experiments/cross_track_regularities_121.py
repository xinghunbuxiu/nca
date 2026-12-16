"""Prototype 121: cross-track feature regularity diagnostic; not a category learner."""
from __future__ import annotations
from collections import defaultdict
from dataclasses import asdict, dataclass
from itertools import combinations
import json
from typing import Iterable, Mapping
from nca.concept_formation import PerceptualObservation

@dataclass(frozen=True)
class FeatureDistribution:
    feature: str
    track_count: int
    total_tracks: int
    observation_count: int
    total_observations: int
    track_ids: tuple[str, ...]
    observation_frequency: float

@dataclass(frozen=True)
class MeasurementDistribution:
    attribute: str
    unit: str
    modality: str
    track_count: int
    measurement_count: int
    minimum: float
    maximum: float
    mean: float
    track_ids: tuple[str, ...]

@dataclass(frozen=True)
class FeatureCooccurrence:
    features: tuple[str, str]
    track_count: int
    observation_count: int
    track_ids: tuple[str, ...]

@dataclass(frozen=True)
class CrossTrackRegularityReport:
    track_count: int
    observation_count: int
    features: tuple[FeatureDistribution, ...]
    measurements: tuple[MeasurementDistribution, ...]
    cooccurrences: tuple[FeatureCooccurrence, ...]

def analyze_cross_track_regularity(tracks: Mapping[str, Iterable[PerceptualObservation]]) -> CrossTrackRegularityReport:
    """Describe recurrence; preserve tracks and exact measurement dimensions."""
    if not isinstance(tracks, Mapping) or not tracks:
        raise ValueError("tracks must be a non-empty mapping")
    normalized, seen = {}, set()
    for track_id, raw in tracks.items():
        if not isinstance(track_id, str) or not track_id.strip():
            raise ValueError("track IDs must be non-empty strings")
        items = tuple(raw)
        if not items:
            raise ValueError(f"track {track_id!r} must contain observations")
        if any(not isinstance(x, PerceptualObservation) for x in items):
            raise TypeError("tracks must contain PerceptualObservation values")
        seqs = [x.sequence for x in items]
        ids = [x.observation_id for x in items]
        if seqs != sorted(seqs) or len(set(seqs)) != len(seqs):
            raise ValueError("sequences within each track must increase strictly")
        if len(set(ids)) != len(ids) or seen.intersection(ids):
            raise ValueError("observation IDs must be globally unique")
        seen.update(ids)
        normalized[track_id] = items
    total_tracks = len(normalized)
    total_observations = sum(map(len, normalized.values()))
    feature_tracks, feature_counts = defaultdict(set), defaultdict(int)
    measurements, pair_tracks, pair_counts = defaultdict(list), defaultdict(set), defaultdict(int)
    for track_id, items in normalized.items():
        for item in items:
            features = tuple(sorted(set(item.features)))
            for feature in features:
                feature_tracks[feature].add(track_id)
                feature_counts[feature] += 1
            for pair in combinations(features, 2):
                pair_tracks[pair].add(track_id)
                pair_counts[pair] += 1
            for value in item.measurements:
                measurements[(value.attribute, value.unit, value.modality)].append((track_id, float(value.value)))
    feature_rows = tuple(FeatureDistribution(
        feature, len(ids), total_tracks, feature_counts[feature], total_observations,
        tuple(sorted(ids)), feature_counts[feature] / total_observations
    ) for feature, ids in sorted(feature_tracks.items(), key=lambda row: (-len(row[1]), row[0])))
    measurement_rows = []
    for (attribute, unit, modality), rows in sorted(measurements.items()):
        values = [value for _, value in rows]
        ids = tuple(sorted({track_id for track_id, _ in rows}))
        measurement_rows.append(MeasurementDistribution(
            attribute, unit, modality, len(ids), len(values), min(values), max(values),
            sum(values) / len(values), ids
        ))
    pairs = tuple(FeatureCooccurrence(
        pair, len(ids), pair_counts[pair], tuple(sorted(ids))
    ) for pair, ids in sorted(pair_tracks.items(), key=lambda row: (-len(row[1]), row[0])))
    return CrossTrackRegularityReport(total_tracks, total_observations, feature_rows, tuple(measurement_rows), pairs)

def run_experiment():
    from nca.proposition_grounding import PerceptualMeasurement
    def obs(identifier, seq, features, diameter):
        return PerceptualObservation(identifier, seq, features, (float(seq), 0.0),
            (PerceptualMeasurement("diameter", diameter, "cm", 0.95, "vision"),))
    tracks = {
        "track-A": (obs("a1", 1, ("round", "red", "firm"), 7.2), obs("a2", 2, ("round", "red", "smooth"), 7.1)),
        "track-B": (obs("b1", 1, ("round", "green", "firm"), 6.8), obs("b2", 2, ("round", "green", "smooth"), 6.9)),
        "track-C": (obs("c1", 1, ("round", "yellow", "soft"), 8.0),),
        "track-D": (obs("d1", 1, ("round", "blue", "smooth"), 8.2),),
    }
    return {"report": asdict(analyze_cross_track_regularity(tracks)),
            "interpretation": "Cross-track recurrence is measurable, but it does not identify a category or essential features."}

if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2))
