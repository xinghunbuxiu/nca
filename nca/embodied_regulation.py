"""Generic homeostatic regulation coupled to non-semantic experience memory.

This is an experimental control loop, not a biologically calibrated model.
The learner sees only internal body-signal vectors, perceived cue features,
and motor candidates supplied by an external motor/body adapter.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite, sqrt
from random import Random
from typing import Iterable, Sequence

from nca.experience_memory import ExperienceMemory, Expectation


def _vector(name: str, values: Iterable[float]) -> tuple[float, ...]:
    try:
        result = tuple(float(value) for value in values)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite numeric vector") from exc
    if not result or any(not isfinite(value) for value in result):
        raise ValueError(f"{name} must be a non-empty finite numeric vector")
    return result


@dataclass(frozen=True)
class MotorCandidate:
    """An opaque low-level motor option; its signature has no built-in meaning."""

    signature: str
    output: tuple[float, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.signature, str) or not self.signature.strip():
            raise ValueError("signature must be non-empty")
        object.__setattr__(self, "output", _vector("output", self.output))


@dataclass(frozen=True)
class ActionSelection:
    candidate: MotorCandidate
    body_before: tuple[float, ...]
    predicted_change: tuple[float, ...] | None
    expected_distance_after: float | None
    current_distance: float
    basis: str


class HomeostaticRegulator:
    """Select opaque motor outputs using internal deviation and learned outcomes.

    The reference vector represents an individual's experimentally supplied
    stable internal range midpoint. It is not a named need or semantic goal.
    """

    def __init__(
        self,
        reference: Iterable[float],
        initial_state: Iterable[float],
        *,
        memory: ExperienceMemory | None = None,
        exploration_probability: float = 0.1,
        seed: int = 0,
    ) -> None:
        self.reference = _vector("reference", reference)
        self.state = _vector("initial_state", initial_state)
        if len(self.reference) != len(self.state):
            raise ValueError("reference and initial_state dimensions must match")
        if not 0.0 <= exploration_probability <= 1.0:
            raise ValueError("exploration_probability must be in [0, 1]")
        self.memory = memory or ExperienceMemory()
        self.exploration_probability = exploration_probability
        self._random = Random(seed)
        self._sequence = max((item.sequence for item in self.memory.experiences), default=0)

    @property
    def deviation(self) -> tuple[float, ...]:
        return tuple(target - current for target, current in zip(self.reference, self.state))

    @property
    def drive_magnitude(self) -> float:
        return self._distance(self.state)

    def _distance(self, state: Sequence[float]) -> float:
        return sqrt(sum((value - target) ** 2 for value, target in zip(state, self.reference)))

    def select(
        self,
        cue_features: Iterable[str],
        candidates: Iterable[MotorCandidate],
    ) -> ActionSelection:
        cue = frozenset(cue_features)
        if not cue or any(not isinstance(item, str) or not item.strip() for item in cue):
            raise ValueError("cue_features must contain non-empty signals")
        options = tuple(candidates)
        if not options or any(not isinstance(item, MotorCandidate) for item in options):
            raise ValueError("candidates must contain MotorCandidate values")
        if len({item.signature for item in options}) != len(options):
            raise ValueError("candidate signatures must be unique")
        current_distance = self.drive_magnitude
        known: list[tuple[float, MotorCandidate, Expectation]] = []
        unknown: list[MotorCandidate] = []
        for candidate in options:
            expectation = self.memory.expect(cue, candidate.signature)
            if expectation is None or len(expectation.predicted_change) != len(self.state):
                unknown.append(candidate)
                continue
            predicted_state = tuple(
                value + change
                for value, change in zip(self.state, expectation.predicted_change)
            )
            known.append((self._distance(predicted_state), candidate, expectation))

        explore = bool(unknown) and (
            not known or self._random.random() < self.exploration_probability
        )
        if explore:
            candidate = self._random.choice(unknown)
            predicted = None
            expected_distance = None
            basis = "UNINFORMED_MOTOR_VARIATION"
        elif known:
            expected_distance, candidate, expectation = min(
                known, key=lambda item: (item[0], item[1].signature)
            )
            predicted = expectation.predicted_change
            basis = "LEARNED_BODY_FEEDBACK"
        else:
            candidate = self._random.choice(options)
            predicted = None
            expected_distance = None
            basis = "UNINFORMED_MOTOR_VARIATION"
        return ActionSelection(
            candidate, self.state, predicted, expected_distance,
            current_distance, basis,
        )

    def complete(
        self,
        selection: ActionSelection,
        body_state_after: Iterable[float],
        cue_features: Iterable[str],
    ):
        """Store the externally measured body result after the selected action."""
        if not isinstance(selection, ActionSelection):
            raise TypeError("selection must be an ActionSelection")
        if selection.body_before != self.state:
            raise ValueError("selection is stale; body state changed before completion")
        after = _vector("body_state_after", body_state_after)
        if len(after) != len(self.state):
            raise ValueError("body-state dimensions must remain consistent")
        self._sequence = max(
            self._sequence,
            max((item.sequence for item in self.memory.experiences), default=0),
        ) + 1
        experience, error = self.memory.experience(
            self._sequence, cue_features, selection.candidate.signature,
            selection.body_before, after,
        )
        self.state = after
        return experience, error
