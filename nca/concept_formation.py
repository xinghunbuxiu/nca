"""Conservative, perception-only provisional concept formation.

This prototype groups an individual's own perceptual episodes. It never accepts
world entity IDs or hidden labels. Similarity is a hypothesis, not identity.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from math import dist

from nca.proposition_grounding import PerceptualMeasurement


@dataclass(frozen=True)
class PerceptualObservation:
    observation_id: str
    sequence: int
    features: tuple[str, ...]
    position: tuple[float, float]
    measurements: tuple[PerceptualMeasurement, ...] = ()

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
        if not isinstance(self.measurements, tuple) or any(not isinstance(item, PerceptualMeasurement) for item in self.measurements):
            raise TypeError("measurements must be a tuple of PerceptualMeasurement")
        keys = [(item.attribute, item.unit, item.modality) for item in self.measurements]
        if len(keys) != len(set(keys)):
            raise ValueError("measurement attribute/unit pairs must be unique per observation")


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
        minimum = max(1, (len(self.observations) + 1) // 2)
        return frozenset(key for key, count in counts.items() if count >= minimum)

    def predicted_position(self, sequence: int) -> tuple[float, float]:
        latest = self.last
        if len(self.observations) < 2:
            return latest.position
        previous = self.observations[-2]
        elapsed = latest.sequence - previous.sequence
        if elapsed <= 0:
            return latest.position
        steps = sequence - latest.sequence
        vx = (latest.position[0] - previous.position[0]) / elapsed
        vy = (latest.position[1] - previous.position[1]) / elapsed
        return latest.position[0] + vx * steps, latest.position[1] + vy * steps


class ConceptLearner:
    """Build tentative concepts from features and predicted spatial continuity.

    A frame is a set of simultaneous perceptions. Matching is one-to-one:
    one detected perception cannot update two concepts, and one concept cannot
    absorb two detections from the same frame. Ambiguous assignments are held
    aside rather than forced. Internal IDs are bookkeeping labels only.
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
        return tuple(self._find_concept(concept_id).observations)

    def feature_profile_for(self, concept_id: str) -> frozenset[str]:
        """Return a descriptive profile learned only from this concept's observations."""
        return self._find_concept(concept_id).feature_profile()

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
        predicted = concept.predicted_position(observation.sequence)
        distance = dist(predicted, observation.position)
        distance_limit = self.max_position_distance * gap
        if distance > distance_limit:
            return None
        feature_score = self._feature_similarity(
            concept.feature_profile(), frozenset(observation.features)
        )
        continuity_score = 1.0 - distance / distance_limit
        return (
            self.feature_weight * feature_score
            + self.continuity_weight * continuity_score
        )

    def observe(self, observation: PerceptualObservation) -> ConceptAssignment:
        """Convenience API for a frame containing exactly one perception."""
        return self.observe_frame(observation.sequence, (observation,))[0]

    def observe_frame(
        self, sequence: int, observations: tuple[PerceptualObservation, ...]
    ) -> tuple[ConceptAssignment, ...]:
        """Associate all perceptions in one frame without leaking world identity."""
        if not isinstance(sequence, int) or sequence <= self._last_sequence:
            raise ValueError("frame sequence must increase monotonically")
        if not observations:
            raise ValueError("a frame must contain at least one perception")
        if any(not isinstance(item, PerceptualObservation) for item in observations):
            raise TypeError("all frame items must be PerceptualObservation instances")
        if any(item.sequence != sequence for item in observations):
            raise ValueError("all perceptions in a frame must share its sequence")
        identifiers = [item.observation_id for item in observations]
        if len(set(identifiers)) != len(identifiers):
            raise ValueError("observation IDs must be unique within a frame")
        if any(item in self._seen_observation_ids for item in identifiers):
            raise ValueError("observation IDs must be globally unique")

        self._last_sequence = sequence
        self._seen_observation_ids.update(identifiers)

        rankings: list[list[ConceptMatch]] = []
        for observation in observations:
            matches = [
                ConceptMatch(concept.concept_id, score)
                for concept in self._concepts
                if (score := self._score(concept, observation)) is not None
                and score >= self.match_threshold
            ]
            matches.sort(key=lambda item: (-item.score, item.concept_id))
            rankings.append(matches)

        # Only mutual, clearly separated best matches are accepted. This
        # conservative rule avoids arbitrary greedy assignment at crossings.
        proposed: dict[int, str] = {}
        for observation_index, matches in enumerate(rankings):
            if not matches:
                continue
            if len(matches) > 1 and (
                matches[0].score - matches[1].score <= self.ambiguity_margin
            ):
                continue
            proposed[observation_index] = matches[0].concept_id

        accepted: dict[int, str] = {}
        for observation_index, concept_id in proposed.items():
            competing = [
                other_index for other_index, other_id in proposed.items()
                if other_id == concept_id and other_index != observation_index
            ]
            if not competing:
                accepted[observation_index] = concept_id
                continue
            own_score = next(
                match.score for match in rankings[observation_index]
                if match.concept_id == concept_id
            )
            competing_scores = [
                next(match.score for match in rankings[index]
                     if match.concept_id == concept_id)
                for index in competing
            ]
            if own_score - max(competing_scores) > self.ambiguity_margin:
                accepted[observation_index] = concept_id

        results: list[ConceptAssignment] = []
        for index, observation in enumerate(observations):
            matches = tuple(rankings[index])
            if index in accepted:
                concept_id = accepted[index]
                self._find_concept(concept_id).observations.append(observation)
                results.append(ConceptAssignment(
                    observation.observation_id, "ASSIGNED", concept_id, matches
                ))
            elif matches:
                self._unassigned.append(observation)
                results.append(ConceptAssignment(
                    observation.observation_id, "AMBIGUOUS", None, matches
                ))
            else:
                concept_id = f"concept-{len(self._concepts) + 1}"
                self._concepts.append(_ProvisionalConcept(concept_id, [observation]))
                results.append(ConceptAssignment(
                    observation.observation_id, "CREATED", concept_id, ()
                ))
        return tuple(results)
