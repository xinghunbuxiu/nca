"""Experience-first Chinese language acquisition primitives.

This module separates immutable raw language observations from revisable,
distributional hypotheses about how candidate units are used. It does not
assign gold POS tags or claim a syntactic/semantic parse.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from math import sqrt
from typing import Mapping, Sequence

from nca.distributional_boundary_learner import DistributionalBoundaryLearner


@dataclass(frozen=True)
class LanguageObservation:
    observation_id: str
    raw_text: str
    source: str = "unspecified"
    context_id: str | None = None


class LanguageExperienceArchive:
    """Append-only raw-input archive; storage never depends on parsing success."""

    def __init__(self) -> None:
        self._observations: list[LanguageObservation] = []
        self._ids: set[str] = set()

    def append(
        self, observation_id: str, raw_text: str, *,
        source: str = "unspecified", context_id: str | None = None,
    ) -> LanguageObservation:
        if not isinstance(observation_id, str) or not observation_id.strip():
            raise ValueError("observation_id must be a non-empty string")
        if observation_id in self._ids:
            raise ValueError(f"duplicate observation_id: {observation_id}")
        if not isinstance(raw_text, str) or not raw_text:
            raise ValueError("raw_text must be a non-empty string")
        if not isinstance(source, str) or not source:
            raise ValueError("source must be a non-empty string")
        if context_id is not None and (
            not isinstance(context_id, str) or not context_id
        ):
            raise ValueError("context_id must be a non-empty string or None")
        item = LanguageObservation(observation_id, raw_text, source, context_id)
        self._observations.append(item)
        self._ids.add(observation_id)
        return item

    def observations(self) -> tuple[LanguageObservation, ...]:
        return tuple(self._observations)

    def raw_mapping(self) -> dict[str, str]:
        return {item.observation_id: item.raw_text for item in self._observations}

    def __len__(self) -> int:
        return len(self._observations)


@dataclass(frozen=True)
class FunctionalProfile:
    surface: str
    occurrence_count: int
    observation_count: int
    context_features: tuple[tuple[str, int], ...]

    def to_dict(self) -> dict:
        return {
            "surface": self.surface,
            "occurrence_count": self.occurrence_count,
            "observation_count": self.observation_count,
            "context_features": [
                {"feature": key, "count": count}
                for key, count in self.context_features
            ],
            "status": "DISTRIBUTIONAL_FUNCTION_HYPOTHESIS",
        }


class DistributionalFunctionLearner:
    """Induce latent usage-function groups from candidate spans and raw contexts.

    Candidate spans may come from the boundary learner. No POS labels, grammar
    rules, entity types, or semantic-role labels are consumed.
    """

    def __init__(self, *, window_radius: int = 2, similarity_threshold: float = 0.45,
                 min_occurrences: int = 2) -> None:
        if type(window_radius) is not int or window_radius < 1:
            raise ValueError("window_radius must be a positive integer")
        if type(min_occurrences) is not int or min_occurrences < 1:
            raise ValueError("min_occurrences must be a positive integer")
        if (isinstance(similarity_threshold, bool)
                or not isinstance(similarity_threshold, (int, float))
                or not 0.0 <= similarity_threshold <= 1.0):
            raise ValueError("similarity_threshold must be between 0 and 1")
        self.window_radius = window_radius
        self.similarity_threshold = float(similarity_threshold)
        self.min_occurrences = min_occurrences
        self._profiles: dict[str, FunctionalProfile] = {}
        self._vectors: dict[str, Counter[str]] = {}
        self._clusters: tuple[tuple[str, ...], ...] = ()
        self._fitted = False

    def _occurrence_features(self, text: str, start: int, end: int) -> Counter[str]:
        features: Counter[str] = Counter()
        for distance in range(1, self.window_radius + 1):
            left = text[start - distance] if start >= distance else "<BOS>"
            right = text[end + distance - 1] if end + distance - 1 < len(text) else "<EOS>"
            features[f"L{distance}:{left}"] += 1
            features[f"R{distance}:{right}"] += 1
        return features

    @staticmethod
    def _cosine(left: Mapping[str, float], right: Mapping[str, float]) -> float:
        keys = set(left) | set(right)
        dot = sum(left.get(key, 0.0) * right.get(key, 0.0) for key in keys)
        left_norm = sqrt(sum(value * value for value in left.values()))
        right_norm = sqrt(sum(value * value for value in right.values()))
        return dot / (left_norm * right_norm) if left_norm and right_norm else 0.0

    def fit(self, observations: Mapping[str, str],
            candidate_surfaces: Sequence[str]) -> dict:
        if not isinstance(observations, Mapping) or not observations:
            raise ValueError("observations must be a non-empty ID-to-text mapping")
        if (isinstance(candidate_surfaces, (str, bytes))
                or not isinstance(candidate_surfaces, Sequence)
                or not candidate_surfaces):
            raise ValueError("candidate_surfaces must be a non-empty sequence")
        if any(not isinstance(s, str) or not s for s in candidate_surfaces):
            raise ValueError("candidate surfaces must be non-empty strings")
        if len(candidate_surfaces) != len(set(candidate_surfaces)):
            raise ValueError("candidate surfaces must be unique")
        for oid, text in observations.items():
            if not isinstance(oid, str) or not oid.strip() or not isinstance(text, str) or not text:
                raise ValueError("observations must contain non-empty IDs and text")

        vectors: dict[str, Counter[str]] = {}
        profiles: dict[str, FunctionalProfile] = {}
        for surface in sorted(candidate_surfaces):
            aggregate: Counter[str] = Counter()
            occurrence_count = 0
            supporting_ids: set[str] = set()
            for oid, text in sorted(observations.items()):
                start = 0
                while True:
                    position = text.find(surface, start)
                    if position < 0:
                        break
                    end = position + len(surface)
                    aggregate.update(self._occurrence_features(text, position, end))
                    occurrence_count += 1
                    supporting_ids.add(oid)
                    start = position + 1
            if occurrence_count >= self.min_occurrences:
                vectors[surface] = aggregate
                profiles[surface] = FunctionalProfile(
                    surface, occurrence_count, len(supporting_ids),
                    tuple(sorted(aggregate.items())),
                )

        # Deterministic complete-link clustering: every new member must be
        # sufficiently similar to every existing member. These are latent
        # usage groups, not named grammatical categories.
        groups: list[list[str]] = []
        for surface in sorted(vectors):
            eligible: list[tuple[float, int]] = []
            for group_index, group in enumerate(groups):
                score = min(
                    self._cosine(vectors[surface], vectors[member])
                    for member in group
                )
                if score >= self.similarity_threshold:
                    eligible.append((score, group_index))
            if eligible:
                _, selected = max(eligible, key=lambda item: (item[0], -item[1]))
                groups[selected].append(surface)
            else:
                groups.append([surface])

        self._vectors = vectors
        self._profiles = profiles
        self._clusters = tuple(tuple(group) for group in groups)
        self._fitted = True
        return {
            "candidate_surface_count": len(candidate_surfaces),
            "eligible_surface_count": len(profiles),
            "unobserved_or_rare_surfaces": sorted(set(candidate_surfaces) - set(profiles)),
            "latent_function_cluster_count": len(self._clusters),
            "clusters": [
                {"cluster_id": index, "surfaces": list(group)}
                for index, group in enumerate(self._clusters)
            ],
            "representation": "offset-aware-character-context-distribution",
            "pos_labels_used": False,
            "grammar_rules_used": False,
            "interpretation": "LATENT_USAGE_GROUPS_NOT_PARTS_OF_SPEECH",
        }

    def profile(self, surface: str) -> dict:
        if not self._fitted:
            raise ValueError("fit must be called before profile")
        item = self._profiles.get(surface)
        return {"status": "UNKNOWN", "surface": surface} if item is None else item.to_dict()

    def similarity(self, left: str, right: str) -> dict:
        if not self._fitted:
            raise ValueError("fit must be called before similarity")
        if left not in self._vectors or right not in self._vectors:
            return {"status": "UNKNOWN", "left": left, "right": right, "similarity": None}
        return {
            "status": "HYPOTHESIS",
            "left": left,
            "right": right,
            "similarity": self._cosine(self._vectors[left], self._vectors[right]),
            "meaning": "context-distribution similarity, not semantic equivalence",
        }

    def clusters(self) -> tuple[tuple[str, ...], ...]:
        if not self._fitted:
            raise ValueError("fit must be called before clusters")
        return self._clusters


class RawToFunctionalAcquisition:
    """Compose raw-span discovery with usage-function induction.

    Boundary candidates are deliberately overlapping hypotheses. This class
    does not choose a single tokenization and does not expose candidate scores
    as probabilities.
    """

    def __init__(
        self, *,
        min_length: int = 2,
        max_length: int = 5,
        boundary_min_occurrences: int = 3,
        boundary_min_distinct_observations: int = 2,
        boundary_min_cohesion: float = 0.0,
        max_candidates: int = 256,
        window_radius: int = 2,
        similarity_threshold: float = 0.45,
        function_min_occurrences: int = 2,
    ) -> None:
        self.boundary = DistributionalBoundaryLearner(
            min_length=min_length,
            max_length=max_length,
            min_occurrences=boundary_min_occurrences,
            min_distinct_observations=boundary_min_distinct_observations,
            min_cohesion=boundary_min_cohesion,
            max_candidates=max_candidates,
        )
        self.functions = DistributionalFunctionLearner(
            window_radius=window_radius,
            similarity_threshold=similarity_threshold,
            min_occurrences=function_min_occurrences,
        )
        self._result: dict | None = None

    def fit(self, observations: Mapping[str, str]) -> dict:
        if not isinstance(observations, Mapping) or not observations:
            raise ValueError("observations must be a non-empty ID-to-text mapping")
        candidates = self.boundary.fit(observations)
        surfaces = tuple(candidate.surface for candidate in candidates)
        if not surfaces:
            self._result = {
                "observation_count": len(observations),
                "candidate_surface_count": 0,
                "eligible_surface_count": 0,
                "candidates": [],
                "function_learning": None,
                "status": "NO_LEXICAL_CANDIDATES",
            }
            return self._result
        function_result = self.functions.fit(observations, surfaces)
        self._result = {
            "observation_count": len(observations),
            "candidate_surface_count": len(candidates),
            "eligible_surface_count": function_result["eligible_surface_count"],
            "candidate_generation": {
                "algorithm": "distributional-boundary-v1",
                "min_length": self.boundary.min_length,
                "max_length": self.boundary.max_length,
                "min_occurrences": self.boundary.min_occurrences,
                "min_distinct_observations": self.boundary.min_distinct_observations,
                "min_cohesion": self.boundary.min_cohesion,
                "max_candidates": self.boundary.max_candidates,
                "ranking_score_is_probability": False,
                "overlapping_candidates_retained": True,
            },
            "candidates": [candidate.to_dict() for candidate in candidates],
            "function_learning": function_result,
            "status": "RAW_TO_FUNCTIONAL_HYPOTHESES",
            "limitations": [
                "candidate spans are hypotheses, not a committed segmentation",
                "latent usage clusters are not POS labels",
                "no phrase or syntactic structure is inferred in this stage",
            ],
        }
        return self._result

    def profile(self, surface: str) -> dict:
        if self._result is None:
            raise ValueError("fit must be called before profile")
        return self.functions.profile(surface)

    def candidate_surfaces(self) -> tuple[str, ...]:
        if self._result is None:
            raise ValueError("fit must be called before candidate_surfaces")
        return tuple(item["surface"] for item in self._result["candidates"])
