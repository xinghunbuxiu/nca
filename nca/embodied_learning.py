"""A minimal embodied-learning loop for one individual.

This is an auditable computational model, not a claim of human subjective
experience or a biologically calibrated model of hunger and emotion.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import exp
from random import Random


def _unit_interval(name: str, value: float) -> None:
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be between 0 and 1")


@dataclass(frozen=True)
class BodilyFeedback:
    """Outcome supplied by the world/body simulation after an action."""

    hunger_relief: float
    discomfort: float

    def __post_init__(self) -> None:
        _unit_interval("hunger_relief", self.hunger_relief)
        _unit_interval("discomfort", self.discomfort)


@dataclass(frozen=True)
class Episode:
    sequence: int
    cue_signature: str
    hunger_before: float
    hunger_after: float
    hunger_relief: float
    discomfort: float
    source: str = "DIRECT"


@dataclass(frozen=True)
class ConditionedExpectation:
    exposures: int
    confidence: float
    expected_hunger_relief: float
    anticipated_discomfort: float


@dataclass(frozen=True)
class DecisionTrace:
    hunger_drive: float
    expected_hunger_relief: float
    anticipated_discomfort: float
    eat_probability: float
    selected_action: str


@dataclass(frozen=True)
class DecisionParameters:
    """Explicit experimental policy parameters, not human constants."""

    hunger_gain: float = 5.0
    relief_gain: float = 1.2
    discomfort_gain: float = 2.5
    action_threshold: float = 2.0


class Individual:
    """One individual with private bodily state and private experience memory."""

    def __init__(
        self,
        *,
        hunger: float = 0.5,
        seed: int = 0,
        decision_parameters: DecisionParameters = DecisionParameters(),
    ) -> None:
        _unit_interval("hunger", hunger)
        self.hunger = hunger
        self.alive = True
        self._episodes: list[Episode] = []
        self._random = Random(seed)
        self._parameters = decision_parameters

    @property
    def episodes(self) -> tuple[Episode, ...]:
        """Return an immutable view of this individual's own experiences."""
        return tuple(self._episodes)

    def increase_hunger(self, amount: float) -> None:
        """Advance a simplified bodily need; this does not create knowledge."""
        if not self.alive:
            raise RuntimeError("a deceased individual cannot change bodily state")
        _unit_interval("amount", amount)
        self.hunger = min(1.0, self.hunger + amount)

    def expectation_for(self, cue_signature: str) -> ConditionedExpectation:
        """Estimate cue-linked outcomes from this individual's direct episodes.

        Confidence shrinks estimates toward 'no learned prediction' when
        evidence is sparse. It is uncertainty handling, not prior knowledge.
        """
        if not cue_signature:
            raise ValueError("cue_signature must not be empty")
        matching = [
            episode for episode in self._episodes
            if episode.cue_signature == cue_signature
        ]
        count = len(matching)
        if count == 0:
            return ConditionedExpectation(0, 0.0, 0.0, 0.0)

        confidence = count / (count + 2.0)
        mean_relief = sum(item.hunger_relief for item in matching) / count
        mean_discomfort = sum(item.discomfort for item in matching) / count
        return ConditionedExpectation(
            exposures=count,
            confidence=confidence,
            expected_hunger_relief=mean_relief * confidence,
            anticipated_discomfort=mean_discomfort * confidence,
        )

    def decision_trace(self, cue_signature: str) -> DecisionTrace:
        """Compute a transparent action tendency without changing state.

        Hunger, expected bodily relief, and anticipated discomfort remain
        separate inputs. A logistic choice policy combines them into a
        probability. Coefficients are experimental parameters, not claims
        about human neurobiology.
        """
        expectation = self.expectation_for(cue_signature)
        parameters = self._parameters
        logit = (
            parameters.hunger_gain * self.hunger
            + parameters.relief_gain * expectation.expected_hunger_relief
            - parameters.discomfort_gain * expectation.anticipated_discomfort
            - parameters.action_threshold
        )
        probability = 1.0 / (1.0 + exp(-logit))
        return DecisionTrace(
            hunger_drive=self.hunger,
            expected_hunger_relief=expectation.expected_hunger_relief,
            anticipated_discomfort=expectation.anticipated_discomfort,
            eat_probability=probability,
            selected_action="UNDECIDED",
        )

    def choose_action(self, cue_signature: str) -> DecisionTrace:
        """Probabilistically choose whether to eat the currently encountered cue."""
        trace = self.decision_trace(cue_signature)
        selected = (
            "EAT"
            if self._random.random() < trace.eat_probability
            else "REFRAIN"
        )
        return DecisionTrace(
            hunger_drive=trace.hunger_drive,
            expected_hunger_relief=trace.expected_hunger_relief,
            anticipated_discomfort=trace.anticipated_discomfort,
            eat_probability=trace.eat_probability,
            selected_action=selected,
        )

    def experience_eating(
        self,
        cue_signature: str,
        feedback: BodilyFeedback,
    ) -> Episode:
        """Apply an actual world outcome and retain the direct experience.

        Feedback is not inferred from the cue. The world/body simulator
        supplies it after eating. A cue signature has no built-in meaning.
        """
        if not self.alive:
            raise RuntimeError("a deceased individual cannot gain experiences")
        if not cue_signature:
            raise ValueError("cue_signature must not be empty")
        hunger_before = self.hunger
        self.hunger = max(0.0, self.hunger - feedback.hunger_relief)
        episode = Episode(
            sequence=len(self._episodes) + 1,
            cue_signature=cue_signature,
            hunger_before=hunger_before,
            hunger_after=self.hunger,
            hunger_relief=feedback.hunger_relief,
            discomfort=feedback.discomfort,
        )
        self._episodes.append(episode)
        return episode
