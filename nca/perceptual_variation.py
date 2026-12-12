"""Descriptive feature-frequency analysis over one provisional perception track.

This module reports recurrence in recorded observations only. It does not infer
object essence, material, viewpoint invariance, or causal effects of actions.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from nca.concept_formation import PerceptualObservation


@dataclass(frozen=True)
class FeatureFrequency:
    feature: str
    present_count: int
    observation_count: int
    frequency: float
    status: str


@dataclass(frozen=True)
class PerceptualVariationProfile:
    observation_count: int
    minimum_observations: int
    features: tuple[FeatureFrequency, ...]


def analyze_feature_frequency(
    observations: Iterable[PerceptualObservation],
    *,
    minimum_observations: int = 3,
    recurrence_threshold: float = 0.8,
    occasional_threshold: float = 0.2,
) -> PerceptualVariationProfile:
    """Summarise how often each observed feature recurs in one supplied track.

    Status values are descriptive:
    - INSUFFICIENT: too few observations to classify recurrence.
    - RECURRENT: present in at least recurrence_threshold of observations.
    - OCCASIONAL: present in at most occasional_threshold of observations.
    - INTERMITTENT: between those thresholds.

    Features never seen in the supplied observations cannot be reported.
    The caller must obtain observations from the individual's own perception
    history; no world identity or hidden simulator properties are accepted.
    """
    if not isinstance(minimum_observations, int) or minimum_observations < 2:
        raise ValueError("minimum_observations must be an integer >= 2")
    if not 0.0 <= occasional_threshold < recurrence_threshold <= 1.0:
        raise ValueError("thresholds must satisfy 0 <= occasional < recurrence <= 1")

    items = tuple(observations)
    if not items:
        raise ValueError("at least one perceptual observation is required")
    if any(not isinstance(item, PerceptualObservation) for item in items):
        raise TypeError("all items must be PerceptualObservation instances")
    identifiers = [item.observation_id for item in items]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("observation IDs must be unique")
    sequences = [item.sequence for item in items]
    if sequences != sorted(sequences) or len(set(sequences)) != len(sequences):
        raise ValueError("observations must have strictly increasing sequences")

    counts: dict[str, int] = {}
    for item in items:
        for feature in set(item.features):
            counts[feature] = counts.get(feature, 0) + 1

    total = len(items)
    result = []
    for feature in sorted(counts):
        count = counts[feature]
        frequency = count / total
        if total < minimum_observations:
            status = "INSUFFICIENT"
        elif frequency >= recurrence_threshold:
            status = "RECURRENT"
        elif frequency <= occasional_threshold:
            status = "OCCASIONAL"
        else:
            status = "INTERMITTENT"
        result.append(FeatureFrequency(feature, count, total, frequency, status))

    return PerceptualVariationProfile(total, minimum_observations, tuple(result))
