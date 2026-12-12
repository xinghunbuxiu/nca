"""A minimal embodied-learning loop for one individual.

This is an auditable computational model, not a claim of human subjective
experience or a biologically calibrated model of hunger and emotion.
"""
from __future__ import annotations

from dataclasses import dataclass, field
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
class ObservedEvent:
    """A perception record; deliberately excludes the actor's private state."""
    event_id: str
    actor_id: str
    cue_signature: str
    observed_action_signature: str
    visible_result_signature: str
    source: str = field(default="OBSERVED", init=False)

    def __post_init__(self) -> None:
        for name in ("event_id", "actor_id", "cue_signature",
                     "observed_action_signature", "visible_result_signature"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")


@dataclass(frozen=True)
class ObservedPattern:
    exposures: int
    outcome_counts: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class CommunicationEvent:
    """A received signal and any co-present reference the listener perceived."""

    message_id: str
    speaker_id: str
    signal_signature: str
    co_present_reference_signature: str | None = None
    source: str = field(default="COMMUNICATED", init=False)

    def __post_init__(self) -> None:
        for name in ("message_id", "speaker_id", "signal_signature"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        reference = self.co_present_reference_signature
        if reference is not None and (
            not isinstance(reference, str) or not reference.strip()
        ):
            raise ValueError("co_present_reference_signature must be non-empty or None")


@dataclass(frozen=True)
class CommunicationAssociation:
    exposures: int
    ungrounded_exposures: int
    reference_counts: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class ObserverReaction:
    """The observer's own bodily/affective response to a perceived event."""

    self_distress: float
    arousal: float

    def __post_init__(self) -> None:
        _unit_interval("self_distress", self.self_distress)
        _unit_interval("arousal", self.arousal)


@dataclass(frozen=True)
class ObservedAffectEpisode:
    sequence: int
    event_id: str
    cue_signature: str
    self_distress: float
    arousal: float
    source: str = field(default="SELF_RESPONSE_TO_OBSERVED_EVENT", init=False)


@dataclass(frozen=True)
class ObservedAffectExpectation:
    exposures: int
    confidence: float
    anticipated_self_distress: float
    anticipated_arousal: float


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
    observed_anticipated_distress: float
    eat_activation: float
    refrain_activation: float
    eat_probability: float
    selected_action: str


@dataclass(frozen=True)
class DecisionParameters:
    """Independent action-channel parameters, not reward weights."""

    baseline_eat_activation: float = 0.05
    baseline_refrain_activation: float = 0.05
    hunger_gain: float = 1.0
    relief_gain: float = 1.0
    discomfort_gain: float = 4.0
    observed_distress_gain: float = 2.0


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
        self._observations: list[ObservedEvent] = []
        self._observed_affect_episodes: list[ObservedAffectEpisode] = []
        self._communications: list[CommunicationEvent] = []
        self._random = Random(seed)
        self._parameters = decision_parameters

    @property
    def episodes(self) -> tuple[Episode, ...]:
        """Return an immutable view of this individual's own experiences."""
        return tuple(self._episodes)

    @property
    def observations(self) -> tuple[ObservedEvent, ...]:
        """This individual's private observation memory."""
        return tuple(self._observations)

    def observe(self, event: ObservedEvent) -> ObservedEvent:
        """Store externally perceived information, never another person's internals."""
        if not self.alive:
            raise RuntimeError("a deceased individual cannot observe events")
        if not isinstance(event, ObservedEvent):
            raise TypeError("event must be an ObservedEvent")
        if any(item.event_id == event.event_id for item in self._observations):
            raise ValueError(f"duplicate observed event_id: {event.event_id}")
        self._observations.append(event)
        return event

    @property
    def communications(self) -> tuple[CommunicationEvent, ...]:
        """Signals this individual actually received; no shared global inbox."""
        return tuple(self._communications)

    def receive_communication(self, event: CommunicationEvent) -> CommunicationEvent:
        """Store a perceived signal without importing the speaker's private knowledge."""
        if not self.alive:
            raise RuntimeError("a deceased individual cannot receive communication")
        if not isinstance(event, CommunicationEvent):
            raise TypeError("event must be a CommunicationEvent")
        if any(item.message_id == event.message_id for item in self._communications):
            raise ValueError(f"duplicate communication message_id: {event.message_id}")
        self._communications.append(event)
        return event

    def communication_associations_for(
        self, signal_signature: str
    ) -> CommunicationAssociation:
        """Count signal/reference co-occurrences without assigning word meaning."""
        if not signal_signature:
            raise ValueError("signal_signature must not be empty")
        matching = [
            item for item in self._communications
            if item.signal_signature == signal_signature
        ]
        counts: dict[str, int] = {}
        ungrounded = 0
        for item in matching:
            reference = item.co_present_reference_signature
            if reference is None:
                ungrounded += 1
            else:
                counts[reference] = counts.get(reference, 0) + 1
        return CommunicationAssociation(
            exposures=len(matching),
            ungrounded_exposures=ungrounded,
            reference_counts=tuple(sorted(counts.items())),
        )

    @property
    def observed_affect_episodes(self) -> tuple[ObservedAffectEpisode, ...]:
        """The observer's own reactions, linked to observed events."""
        return tuple(self._observed_affect_episodes)

    def respond_to_observation(
        self, event_id: str, reaction: ObserverReaction
    ) -> ObservedAffectEpisode:
        """Record this observer's own response to an event they perceived.

        Reaction values come from the observer's body/affect simulation.
        They are never copied from the actor's private bodily state.
        """
        if not self.alive:
            raise RuntimeError("a deceased individual cannot respond to observations")
        if not isinstance(event_id, str) or not event_id:
            raise ValueError("event_id must be a non-empty string")
        if not isinstance(reaction, ObserverReaction):
            raise TypeError("reaction must be an ObserverReaction")
        event = next(
            (item for item in self._observations if item.event_id == event_id),
            None,
        )
        if event is None:
            raise ValueError("cannot respond to an event this individual did not observe")
        if any(item.event_id == event_id for item in self._observed_affect_episodes):
            raise ValueError(f"duplicate response for observed event: {event_id}")
        episode = ObservedAffectEpisode(
            sequence=len(self._observed_affect_episodes) + 1,
            event_id=event.event_id,
            cue_signature=event.cue_signature,
            self_distress=reaction.self_distress,
            arousal=reaction.arousal,
        )
        self._observed_affect_episodes.append(episode)
        return episode

    def observed_expectation_for(self, cue_signature: str) -> ObservedAffectExpectation:
        """Estimate the observer's own learned reaction to a previously seen cue."""
        if not cue_signature:
            raise ValueError("cue_signature must not be empty")
        matching = [
            item for item in self._observed_affect_episodes
            if item.cue_signature == cue_signature
        ]
        count = len(matching)
        if count == 0:
            return ObservedAffectExpectation(0, 0.0, 0.0, 0.0)
        confidence = count / (count + 2.0)
        mean_distress = sum(item.self_distress for item in matching) / count
        mean_arousal = sum(item.arousal for item in matching) / count
        return ObservedAffectExpectation(
            exposures=count,
            confidence=confidence,
            anticipated_self_distress=mean_distress * confidence,
            anticipated_arousal=mean_arousal * confidence,
        )

    def observed_pattern_for(self, cue_signature: str) -> ObservedPattern:
        """Count visible result signatures without interpreting cause or meaning."""
        if not cue_signature:
            raise ValueError("cue_signature must not be empty")
        counts: dict[str, int] = {}
        for event in self._observations:
            if event.cue_signature == cue_signature:
                counts[event.visible_result_signature] = (
                    counts.get(event.visible_result_signature, 0) + 1
                )
        return ObservedPattern(
            exposures=sum(counts.values()),
            outcome_counts=tuple(sorted(counts.items())),
        )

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
        """Compare independent stochastic action channels.

        Hunger and expected relief activate the EAT channel. Anticipated
        discomfort activates REFRAIN, but its influence is gated by current
        hunger urgency. The probability is the EAT channel's share of total
        activation. No single reward score is formed; channel activations
        remain inspectable. Parameters are experimental, not biological.
        """
        expectation = self.expectation_for(cue_signature)
        observed_expectation = self.observed_expectation_for(cue_signature)
        parameters = self._parameters
        eat_activation = (
            parameters.baseline_eat_activation
            + parameters.hunger_gain * self.hunger
            + parameters.relief_gain * expectation.expected_hunger_relief
        )
        refrain_activation = (
            parameters.baseline_refrain_activation
            + parameters.discomfort_gain
            * expectation.anticipated_discomfort
            * (1.0 - self.hunger)
            + parameters.observed_distress_gain
            * observed_expectation.anticipated_self_distress
            * (1.0 - self.hunger)
        )
        total_activation = eat_activation + refrain_activation
        probability = eat_activation / total_activation
        return DecisionTrace(
            hunger_drive=self.hunger,
            expected_hunger_relief=expectation.expected_hunger_relief,
            anticipated_discomfort=expectation.anticipated_discomfort,
            observed_anticipated_distress=observed_expectation.anticipated_self_distress,
            eat_activation=eat_activation,
            refrain_activation=refrain_activation,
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
            observed_anticipated_distress=trace.observed_anticipated_distress,
            eat_activation=trace.eat_activation,
            refrain_activation=trace.refrain_activation,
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
