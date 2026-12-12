"""Conservative, perception-only provisional concept formation.

This prototype groups an individual's own perceptual episodes. It never accepts
world entity IDs or hidden labels. Similarity is a hypothesis, not identity.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from math import dist


@dataclass(frozen=True)
class PerceptualObservation:
    observation_id: str
    sequence: int
    features: tuple[str, ...]
    position: tuple[float, float]

    def __post_init__(self) -> None:
        if not isinstance(self.observation_id, str) or not self.observation_id.strip():
            raise ValueError("observation_id must be non-empty")
        if not isinstance(self.sequence, int) or self.sequence < 0:
            raise ValueError("sequence must be a non-negative integer")
        if not self.features or any(
            not isinstance(item, str) or not item.strip() for item in self.features
        ):
            raise ValueError("features must contain non-empty perceptual feature strings")
        if len(set(self.features)) != len(self.features):
            raise ValueError("features must not contain duplicates")
        if len(self.position) != 2:
            raise ValueError("position must contain two perceived coordinates")


@dataclass(frozen=True)
class ConceptMatch:
    concept_id: str
    score: float


@dataclass(frozen=True)
class ConceptAssignment:
    observation_id: str
    status: str
    concept_id: str | None
    candidates: tuple[ConceptMatch, ...]


@dataclass
class _ProvisionalConcept:
    concept_id: str
    observations: list[PerceptualObservation] = field(default_factory=list)

    @property
    def last(self) -> PerceptualObservation:
        return self.observations[-1]

    def feature_profile(self) -> frozenset[str]:
        counts: dict[str, int] = {}
        for observation in self.observations:
            for feature in observation.features:
                counts[feature] = counts.get(feature, 0) + 1
        # Features recurring in at least half of this concept's observations
        # are treated as its current stable profile, not as ground truth.
        minimum = max(1, (len(self.observations) + 1) // 2)
        return frozenset(key for key, count in counts.items() if count >= minimum)


class ConceptLearner:
    """Build tentative object concepts from similarity and spatial continuity.

    Feature overlap and short-range continuity are weak perceptual cues.
    Ambiguous matches are left unresolved instead of being forced together.
    Internal concept IDs are bookkeeping labels only.
    """

    def __init__(
        self,
        *,
        feature_weight: float = 0.7,
        continuity_weight: float = 0.3,
        match_threshold: float = 0.55,
        ambiguity_margin: float = 0.12,
        max_position_distance: float = 1.5,
        max_sequence_gap: int = 2,
    ) -> None:
        if feature_weight <= 0 or continuity_weight <= 0:
            raise ValueError("matching weights must be positive")
        if abs(feature_weight + continuity_weight - 1.0) > 1e-9:
            raise ValueError("matching weights must sum to 1")
        if not 0.0 < match_threshold <= 1.0:
            raise ValueError("match_threshold must be in (0, 1]")
        if not 0.0 <= ambiguity_margin < 1.0:
            raise ValueError("ambiguity_margin must be in [0, 1)")
        if max_position_distance <= 0 or max_sequence_gap < 1:
            raise ValueError("continuity limits must be positive")
        self.feature_weight = feature_weight
        self.continuity_weight = continuity_weight
        self.match_threshold = match_threshold
        self.ambiguity_margin = ambiguity_margin
        self.max_position_distance = max_position_distance
        self.max_sequence_gap = max_sequence_gap
        self._concepts: list[_ProvisionalConcept] = []
        self._seen_observation_ids: set[str] = set()
        self._last_sequence = -1
        self._unassigned: list[PerceptualObservation] = []

    @property
    def concept_ids(self) -> tuple[str, ...]:
        return tuple(item.concept_id for item in self._concepts)

    @property
    def unassigned_observations(self) -> tuple[PerceptualObservation, ...]:
        return tuple(self._unassigned)

    def observations_for(self, concept_id: str) -> tuple[PerceptualObservation, ...]:
        concept = self._find_concept(concept_id)
        return tuple(concept.observations)

    def _find_concept(self, concept_id: str) -> _ProvisionalConcept:
        for concept in self._concepts:
            if concept.concept_id == concept_id:
                return concept
        raise KeyError(concept_id)

    @staticmethod
    def _feature_similarity(left: frozenset[str], right: frozenset[str]) -> float:
        union = left | right
        return len(left & right) / len(union) if union else 0.0

    def _score(
        self, concept: _ProvisionalConcept, observation: PerceptualObservation
    ) -> float | None:
        previous = concept.last
        gap = observation.sequence - previous.sequence
        if gap < 1 or gap > self.max_sequence_gap:
            return None
        distance = dist(previous.position, observation.position)
        if distance > self.max_position_distance:
            return None
        feature_score = self._feature_similarity(
            concept.feature_profile(), frozenset(observation.features)
        )
        continuity_score = 1.0 - distance / self.max_position_distance
        return (
            self.feature_weight * feature_score
            + self.continuity_weight * continuity_score
        )

    def observe(self, observation: PerceptualObservation) -> ConceptAssignment:
        if not isinstance(observation, PerceptualObservation):
            raise TypeError("observation must be a PerceptualObservation")
        if observation.observation_id in self._seen_observation_ids:
            raise ValueError(f"duplicate observation_id: {observation.observation_id}")
        if observation.sequence <= self._last_sequence:
            raise ValueError("observations must arrive in strictly increasing sequence order")

        self._seen_observation_ids.add(observation.observation_id)
        self._last_sequence = observation.sequence
        ranked = [
            ConceptMatch(concept.concept_id, score)
            for concept in self._concepts
            if (score := self._score(concept, observation)) is not None
        ]
        ranked.sort(key=lambda item: (-item.score, item.concept_id))
        qualifying = [item for item in ranked if item.score >= self.match_threshold]

        if len(qualifying) > 1 and (
            qualifying[0].score - qualifying[1].score <= self.ambiguity_margin
        ):
            self._unassigned.append(observation)
            return ConceptAssignment(
                observation.observation_id, "AMBIGUOUS", None, tuple(qualifying)
            )

        if qualifying:
            selected = qualifying[0]
            self._find_concept(selected.concept_id).observations.append(observation)
            return ConceptAssignment(
                observation.observation_id, "ASSIGNED", selected.concept_id,
                tuple(qualifying),
            )

        concept_id = f"concept-{len(self._concepts) + 1}"
        self._concepts.append(
            _ProvisionalConcept(concept_id, [observation])
        )
        return ConceptAssignment(
            observation.observation_id, "CREATED", concept_id, tuple(ranked)
        )
