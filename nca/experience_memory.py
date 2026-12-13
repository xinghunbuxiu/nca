"""Experience-based expectation, prediction error, and similarity transfer.

The learner stores only perceived cue features, an action signature, and
body-signal changes supplied after the action. It has no world-state access
and assigns no semantic meaning to sensory or bodily dimensions.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Iterable


def _vector(name: str, values: Iterable[float]) -> tuple[float, ...]:
    result = tuple(float(value) for value in values)
    if not result or any(not isfinite(value) for value in result):
        raise ValueError(f"{name} must be a non-empty finite numeric vector")
    return result


def _similarity(left: frozenset[str], right: frozenset[str]) -> float:
    union = left | right
    return len(left & right) / len(union) if union else 0.0


@dataclass(frozen=True)
class Experience:
    sequence: int
    cue_features: frozenset[str]
    action_signature: str
    body_change: tuple[float, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.sequence, int) or self.sequence < 0:
            raise ValueError("sequence must be a non-negative integer")
        if not self.cue_features or any(
            not isinstance(item, str) or not item.strip()
            for item in self.cue_features
        ):
            raise ValueError("cue_features must contain non-empty signals")
        if not isinstance(self.action_signature, str) or not self.action_signature.strip():
            raise ValueError("action_signature must be non-empty")
        _vector("body_change", self.body_change)


@dataclass(frozen=True)
class Expectation:
    predicted_change: tuple[float, ...]
    confidence: float
    supporting_experiences: int
    similarity: float


@dataclass(frozen=True)
class PredictionError:
    expected_change: tuple[float, ...]
    actual_change: tuple[float, ...]
    component_error: tuple[float, ...]
    magnitude: float


class ExperienceMemory:
    """A small non-semantic memory with conservative similarity transfer."""

    def __init__(
        self,
        *,
        minimum_similarity: float = 0.5,
        maximum_sequence_gap: int = 1_000_000,
    ) -> None:
        if not 0.0 <= minimum_similarity <= 1.0:
            raise ValueError("minimum_similarity must be in [0, 1]")
        if maximum_sequence_gap < 1:
            raise ValueError("maximum_sequence_gap must be positive")
        self.minimum_similarity = minimum_similarity
        self.maximum_sequence_gap = maximum_sequence_gap
        self._experiences: list[Experience] = []
        self._last_sequence = -1

    @property
    def experiences(self) -> tuple[Experience, ...]:
        return tuple(self._experiences)

    def expect(
        self, cue_features: Iterable[str], action_signature: str
    ) -> Expectation | None:
        cue = frozenset(cue_features)
        if not cue or any(not isinstance(item, str) or not item.strip() for item in cue):
            raise ValueError("cue_features must contain non-empty signals")
        if not isinstance(action_signature, str) or not action_signature.strip():
            raise ValueError("action_signature must be non-empty")
        matches = [
            (score, item)
            for item in self._experiences
            if item.action_signature == action_signature
            and (score := _similarity(cue, item.cue_features))
                >= self.minimum_similarity
        ]
        if not matches:
            return None
        best = max(score for score, _ in matches)
        nearest = [item for score, item in matches if score == best]
        dimensions = {len(item.body_change) for item in nearest}
        if len(dimensions) != 1:
            return None
        count = len(nearest)
        mean = tuple(
            sum(item.body_change[index] for item in nearest) / count
            for index in range(next(iter(dimensions)))
        )
        confidence = (count / (count + 2.0)) * best
        return Expectation(mean, confidence, count, best)

    def experience(
        self,
        sequence: int,
        cue_features: Iterable[str],
        action_signature: str,
        body_signal_before: Iterable[float],
        body_signal_after: Iterable[float],
    ) -> tuple[Experience, PredictionError | None]:
        """Compare actual body feedback with prior expectation, then store it."""
        if not isinstance(sequence, int) or sequence <= self._last_sequence:
            raise ValueError("experience sequence must increase monotonically")
        before = _vector("body_signal_before", body_signal_before)
        after = _vector("body_signal_after", body_signal_after)
        if len(before) != len(after):
            raise ValueError("body signal dimensions must remain consistent")
        cue = frozenset(cue_features)
        expected = self.expect(cue, action_signature)
        actual = tuple(right - left for left, right in zip(before, after))
        error = None
        if expected is not None and len(expected.predicted_change) == len(actual):
            components = tuple(
                observed - predicted
                for observed, predicted in zip(actual, expected.predicted_change)
            )
            error = PredictionError(
                expected.predicted_change,
                actual,
                components,
                sum(value * value for value in components) ** 0.5,
            )
        item = Experience(sequence, cue, action_signature, actual)
        self._experiences.append(item)
        self._last_sequence = sequence
        return item, error
