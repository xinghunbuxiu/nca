"""Active exploration from an individual's own action/perception history.

The planner predicts only from previously experienced transitions. It never
queries a world simulator or receives hidden object identity/properties.
A selected motor command has no built-in semantic meaning; an external body
and world simulator must execute it and return the resulting perception.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import dist
from typing import Iterable


@dataclass(frozen=True)
class MotorCommand:
    """Low-level movement parameters, not a named skill or tool action."""

    command_id: str
    movement: tuple[float, float]
    contact: float = 0.0

    def __post_init__(self) -> None:
        if not isinstance(self.command_id, str) or not self.command_id.strip():
            raise ValueError("command_id must be non-empty")
        if len(self.movement) != 2:
            raise ValueError("movement must contain two values")
        if any(not isinstance(value, (int, float)) for value in self.movement):
            raise TypeError("movement values must be numeric")
        if not isinstance(self.contact, (int, float)) or self.contact < 0:
            raise ValueError("contact must be a non-negative number")


@dataclass(frozen=True)
class PerceptualHypothesis:
    """A provisional profile formed from the individual's own observations."""

    hypothesis_id: str
    features: frozenset[str]

    def __post_init__(self) -> None:
        if not self.hypothesis_id:
            raise ValueError("hypothesis_id must be non-empty")
        if not self.features or any(not item for item in self.features):
            raise ValueError("features must be non-empty")


@dataclass(frozen=True)
class ActionExperience:
    """A directly experienced transition; outcome is supplied after execution."""

    sequence: int
    before_features: frozenset[str]
    command: MotorCommand
    after_features: frozenset[str]

    def __post_init__(self) -> None:
        if self.sequence < 0:
            raise ValueError("sequence must be non-negative")
        if not self.before_features or not self.after_features:
            raise ValueError("before and after features must be non-empty")


@dataclass(frozen=True)
class OutcomePrediction:
    command_id: str
    predicted_features: frozenset[str]
    confidence: float
    supporting_experiences: int


@dataclass(frozen=True)
class ExplorationChoice:
    command: MotorCommand | None
    expected_separation: float
    predictions: tuple[tuple[str, tuple[OutcomePrediction, ...]], ...]
    status: str


def _jaccard(left: frozenset[str], right: frozenset[str]) -> float:
    union = left | right
    return len(left & right) / len(union) if union else 0.0


class ActiveExplorer:
    """Select a motor command that may distinguish competing hypotheses.

    For each hypothesis/command pair, the explorer retrieves similar *direct*
    past transitions made under the same command. It then scores a command by
    the average pairwise dissimilarity of its predicted outcomes across
    hypotheses. Unknown predictions are not fabricated and cannot win.
    """

    def __init__(self, *, minimum_similarity: float = 0.25) -> None:
        if not 0.0 <= minimum_similarity <= 1.0:
            raise ValueError("minimum_similarity must be in [0, 1]")
        self.minimum_similarity = minimum_similarity
        self._experiences: list[ActionExperience] = []
        self._last_sequence = -1

    @property
    def experiences(self) -> tuple[ActionExperience, ...]:
        return tuple(self._experiences)

    def record_outcome(
        self,
        sequence: int,
        before_features: Iterable[str],
        command: MotorCommand,
        after_features: Iterable[str],
    ) -> ActionExperience:
        """Record feedback after the body/world has actually executed a command."""
        if not isinstance(command, MotorCommand):
            raise TypeError("command must be a MotorCommand")
        before = frozenset(before_features)
        after = frozenset(after_features)
        if not before or not after or any(not item for item in before | after):
            raise ValueError("perceptual feature sets must be non-empty")
        if not isinstance(sequence, int) or sequence <= self._last_sequence:
            raise ValueError("experience sequence must increase monotonically")
        episode = ActionExperience(sequence, before, command, after)
        self._experiences.append(episode)
        self._last_sequence = sequence
        return episode

    def predict(
        self, hypothesis: PerceptualHypothesis, command: MotorCommand
    ) -> OutcomePrediction | None:
        """Predict from the nearest matching self-experienced transitions."""
        matches = [
            (_jaccard(hypothesis.features, item.before_features), item)
            for item in self._experiences
            if item.command == command
        ]
        matches = [
            (score, item) for score, item in matches
            if score >= self.minimum_similarity
        ]
        if not matches:
            return None
        best_score = max(score for score, _ in matches)
        nearest = [item for score, item in matches if score == best_score]
        counts: dict[frozenset[str], int] = {}
        for item in nearest:
            counts[item.after_features] = counts.get(item.after_features, 0) + 1
        predicted = min(counts, key=lambda features: (-counts[features], tuple(sorted(features))))
        confidence = best_score * counts[predicted] / len(nearest)
        return OutcomePrediction(
            command.command_id, predicted, confidence, len(nearest)
        )

    def choose(
        self,
        hypotheses: Iterable[PerceptualHypothesis],
        commands: Iterable[MotorCommand],
    ) -> ExplorationChoice:
        """Choose the command with greatest predicted outcome separation.

        At least two hypotheses and one command with predictions for every
        hypothesis are required. Ties resolve by command_id for reproducibility.
        """
        candidates = tuple(hypotheses)
        actions = tuple(commands)
        if len(candidates) < 2:
            raise ValueError("at least two competing hypotheses are required")
        if len({item.hypothesis_id for item in candidates}) != len(candidates):
            raise ValueError("hypothesis IDs must be unique")
        if len({item.command_id for item in actions}) != len(actions):
            raise ValueError("command IDs must be unique")
        if not actions:
            raise ValueError("at least one motor command is required")

        ranked: list[tuple[float, str, MotorCommand, tuple[OutcomePrediction, ...]]] = []
        for command in actions:
            predictions = tuple(
                self.predict(hypothesis, command) for hypothesis in candidates
            )
            if any(item is None for item in predictions):
                continue
            known = tuple(item for item in predictions if item is not None)
            separation = sum(
                1.0 - _jaccard(left.predicted_features, right.predicted_features)
                for index, left in enumerate(known)
                for right in known[index + 1:]
            ) / (len(known) * (len(known) - 1) / 2)
            # Penalize weak evidence without pretending confidence is calibrated.
            separation *= sum(item.confidence for item in known) / len(known)
            ranked.append((separation, command.command_id, command, known))

        if not ranked:
            return ExplorationChoice(None, 0.0, (), "NO_SUPPORTED_PREDICTION")
        ranked.sort(key=lambda item: (-item[0], item[1]))
        best = ranked[0]
        details = tuple(
            (hypothesis.hypothesis_id, (prediction,))
            for hypothesis, prediction in zip(candidates, best[3])
        )
        return ExplorationChoice(best[2], best[0], details, "SELECTED")
