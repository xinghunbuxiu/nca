"""Unsupervised concept candidates from unlabeled numeric observations.

NCA-2.0a is a small, deterministic baseline: complete-link agglomeration
forms recurring groups without class labels or a predefined cluster count.
It is not a semantic language model or a claim of general intelligence.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite, sqrt
from typing import Iterable


@dataclass(frozen=True)
class Observation:
    observation_id: str
    values: tuple[float, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.observation_id, str) or not self.observation_id.strip():
            raise ValueError("observation_id must be a non-empty string")
        try:
            values = tuple(self.values)
        except TypeError as exc:
            raise ValueError("values must be a non-empty numeric sequence") from exc
        if not values:
            raise ValueError("values must be a non-empty numeric sequence")
        normalized = []
        for value in values:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError("observation values must be finite numbers")
            number = float(value)
            if not isfinite(number):
                raise ValueError("observation values must be finite numbers")
            normalized.append(number)
        object.__setattr__(self, "values", tuple(normalized))


@dataclass(frozen=True)
class Concept:
    concept_id: str
    member_ids: tuple[str, ...]
    prototype: tuple[float, ...]
    radius: float
    support: int
    bounds: tuple[tuple[float, float], ...]


class ConceptLearner:
    """Batch concept formation with deterministic complete-link clustering.

    The learner sees only observation IDs and numeric measurements. It never
    receives latent class labels, target concept names, or a requested cluster
    count. Small clusters remain unconfirmed observations.
    """

    def __init__(
        self,
        distance_threshold: float = 2.5,
        min_support: int = 3,
        max_observations: int = 128,
        tie_tolerance: float = 1e-9,
    ) -> None:
        if not isinstance(distance_threshold, (int, float)) or isinstance(distance_threshold, bool) or not isfinite(float(distance_threshold)) or distance_threshold <= 0:
            raise ValueError("distance_threshold must be a finite number > 0")
        if not isinstance(min_support, int) or isinstance(min_support, bool) or min_support < 2:
            raise ValueError("min_support must be an integer >= 2")
        if not isinstance(max_observations, int) or isinstance(max_observations, bool) or max_observations < min_support:
            raise ValueError("max_observations must be an integer >= min_support")
        if not isinstance(tie_tolerance, (int, float)) or isinstance(tie_tolerance, bool) or not isfinite(float(tie_tolerance)) or tie_tolerance < 0:
            raise ValueError("tie_tolerance must be a finite number >= 0")
        self.distance_threshold = float(distance_threshold)
        self.min_support = min_support
        self.max_observations = max_observations
        self.tie_tolerance = float(tie_tolerance)
        self.observations: tuple[Observation, ...] = ()
        self.concepts: tuple[Concept, ...] = ()
        self.unassigned_observation_ids: tuple[str, ...] = ()
        self.dimension_count: int | None = None

    @staticmethod
    def _distance(left: tuple[float, ...], right: tuple[float, ...]) -> float:
        return sqrt(sum((a - b) ** 2 for a, b in zip(left, right)))

    @staticmethod
    def _cluster_key(cluster: tuple[int, ...], rows: tuple[Observation, ...]) -> tuple[str, ...]:
        return tuple(sorted(rows[index].observation_id for index in cluster))

    def fit(self, observations: Iterable[Observation]) -> tuple[Concept, ...]:
        rows = tuple(observations)
        if not rows:
            raise ValueError("observations must not be empty")
        if len(rows) > self.max_observations:
            raise ValueError(
                f"observation count {len(rows)} exceeds max_observations {self.max_observations}"
            )
        if any(not isinstance(row, Observation) for row in rows):
            raise ValueError("all inputs must be Observation instances")
        if len({row.observation_id for row in rows}) != len(rows):
            raise ValueError("observation IDs must be unique")
        dimension_count = len(rows[0].values)
        if any(len(row.values) != dimension_count for row in rows):
            raise ValueError("all observations must have the same dimension count")

        # Canonical ordering makes tie-breaking independent of input order.
        rows = tuple(sorted(rows, key=lambda row: row.observation_id))
        count = len(rows)
        distances = [[0.0] * count for _ in range(count)]
        for left in range(count):
            for right in range(left + 1, count):
                distance = self._distance(rows[left].values, rows[right].values)
                distances[left][right] = distance
                distances[right][left] = distance

        clusters: list[tuple[int, ...]] = [(index,) for index in range(count)]
        while len(clusters) > 1:
            best = None
            for left in range(len(clusters)):
                for right in range(left + 1, len(clusters)):
                    left_key = self._cluster_key(clusters[left], rows)
                    right_key = self._cluster_key(clusters[right], rows)
                    pair_distance = max(
                        distances[a][b]
                        for a in clusters[left]
                        for b in clusters[right]
                    )
                    candidate = (pair_distance, left_key, right_key, left, right)
                    if best is None or candidate < best:
                        best = candidate
            if best is None or best[0] > self.distance_threshold:
                break
            _, _, _, left, right = best
            merged = tuple(sorted((*clusters[left], *clusters[right])))
            clusters[left] = merged
            clusters.pop(right)
            clusters.sort(key=lambda cluster: self._cluster_key(cluster, rows))

        concepts = []
        unassigned = []
        for cluster in clusters:
            members = tuple(sorted(rows[index].observation_id for index in cluster))
            if len(members) < self.min_support:
                unassigned.extend(members)
                continue
            vectors = [rows[index].values for index in cluster]
            prototype = tuple(
                sum(vector[dimension] for vector in vectors) / len(vectors)
                for dimension in range(dimension_count)
            )
            radius = max(self._distance(vector, prototype) for vector in vectors)
            bounds = tuple(
                (
                    min(vector[dimension] for vector in vectors),
                    max(vector[dimension] for vector in vectors),
                )
                for dimension in range(dimension_count)
            )
            concepts.append(Concept(
                concept_id=f"concept:{members[0]}",
                member_ids=members,
                prototype=prototype,
                radius=radius,
                support=len(members),
                bounds=bounds,
            ))

        self.observations = rows
        self.dimension_count = dimension_count
        self.concepts = tuple(sorted(concepts, key=lambda concept: concept.concept_id))
        self.unassigned_observation_ids = tuple(sorted(unassigned))
        return self.concepts

    def predict(self, observation: Observation) -> dict:
        if not isinstance(observation, Observation):
            raise ValueError("input must be an Observation")
        if self.dimension_count is None:
            raise ValueError("fit must be called before predict")
        if len(observation.values) != self.dimension_count:
            raise ValueError("observation dimension count does not match fitted model")
        if not self.concepts:
            return {
                "observation_id": observation.observation_id,
                "status": "UNKNOWN",
                "concept_id": None,
                "distance": None,
                "candidate_concepts": [],
            }

        ranked = sorted(
            (
                (self._distance(observation.values, concept.prototype), concept.concept_id)
                for concept in self.concepts
            ),
            key=lambda item: (item[0], item[1]),
        )
        best_distance, best_id = ranked[0]
        if best_distance > self.distance_threshold:
            status, concept_id, candidates = "UNKNOWN", None, []
        elif (
            len(ranked) > 1
            and ranked[1][0] <= self.distance_threshold
            and ranked[1][0] - best_distance <= self.tie_tolerance
        ):
            status, concept_id = "AMBIGUOUS", None
            candidates = [ranked[0][1], ranked[1][1]]
        else:
            status, concept_id, candidates = "PREDICTED", best_id, [best_id]
        return {
            "observation_id": observation.observation_id,
            "status": status,
            "concept_id": concept_id,
            "distance": best_distance,
            "candidate_concepts": candidates,
        }
