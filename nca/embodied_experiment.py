"""Explicit orchestration for perception, provisional concepts, action, and feedback.

The coordinator connects existing components without granting the learner access
to simulator state. Competing interpretations remain caller-supplied until a
separate mechanism can derive them from an individual's own evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from nca.active_exploration import (
    ActiveExplorer,
    ExplorationChoice,
    MotorCommand,
    PerceptualHypothesis,
)
from nca.concept_formation import ConceptAssignment, ConceptLearner, PerceptualObservation
from nca.embodied_world import Body, EmbodiedWorld, PerceivedObject, WorldStep


@dataclass(frozen=True)
class ExperimentStep:
    world_step: WorldStep
    assignments: tuple[ConceptAssignment, ...]
    target_status: str
    experience_recorded: bool


@dataclass(frozen=True)
class ExplorationStep:
    choice: ExplorationChoice
    step: ExperimentStep | None


class EmbodiedExperiment:
    """Connect an individual's perception learner to one body and one world."""

    def __init__(
        self,
        world: EmbodiedWorld,
        body: Body,
        *,
        concepts: ConceptLearner | None = None,
        explorer: ActiveExplorer | None = None,
    ) -> None:
        if not isinstance(world, EmbodiedWorld) or not isinstance(body, Body):
            raise TypeError("world and body instances are required")
        self.world = world
        self.body = body
        self.concepts = concepts or ConceptLearner()
        self.explorer = explorer or ActiveExplorer()
        self._started = False
        self._perceptions: tuple[PerceivedObject, ...] = ()
        self._assignments: tuple[ConceptAssignment, ...] = ()
        self._concept_by_observation: dict[str, str] = {}

    @property
    def perceptions(self) -> tuple[PerceivedObject, ...]:
        return self._perceptions

    @property
    def assignments(self) -> tuple[ConceptAssignment, ...]:
        return self._assignments

    def _learn_frame(
        self, perceptions: tuple[PerceivedObject, ...]
    ) -> tuple[ConceptAssignment, ...]:
        if not perceptions:
            # An empty sensory frame is meaningful absence of current input.
            # It advances world time but must not fabricate an object record.
            return ()
        observations = tuple(
            PerceptualObservation(
                observation_id=item.observation_id,
                sequence=item.sequence,
                features=item.features,
                position=item.position,
            )
            for item in perceptions
        )
        assignments = self.concepts.observe_frame(
            perceptions[0].sequence, observations
        )
        for assignment in assignments:
            if assignment.concept_id is not None:
                self._concept_by_observation[assignment.observation_id] = (
                    assignment.concept_id
                )
        return assignments

    def start(self) -> WorldStep:
        """Obtain the first sensory frame without moving the body."""
        if self._started:
            raise RuntimeError("experiment has already started")
        initial = self.world.execute(
            self.body, MotorCommand("initial-sensory-sample", (0.0, 0.0))
        )
        self._started = True
        self._perceptions = initial.perceptions
        self._assignments = self._learn_frame(initial.perceptions)
        return initial

    def step(
        self, command: MotorCommand, *, target_observation_id: str
    ) -> ExperimentStep:
        """Execute one action and record only a confidently tracked target.

        The target is selected from the individual's current sensory frame.
        A post-action transition is recorded only when the concept learner
        assigns a post-action perception to the same provisional concept.
        Disappearance or ambiguous reassignment remains UNKNOWN.
        """
        if not self._started:
            raise RuntimeError("call start() before executing actions")
        if not isinstance(command, MotorCommand):
            raise TypeError("command must be a MotorCommand")
        target = next(
            (item for item in self._perceptions
             if item.observation_id == target_observation_id),
            None,
        )
        if target is None:
            raise KeyError(target_observation_id)
        concept_id = self._concept_by_observation.get(target_observation_id)
        if concept_id is None:
            raise ValueError("target has no provisional concept assignment")

        result = self.world.execute(self.body, command)
        assignments = self._learn_frame(result.perceptions)
        matched = next(
            (
                item for item in assignments
                if item.status == "ASSIGNED" and item.concept_id == concept_id
            ),
            None,
        )
        recorded = False
        target_status = "UNKNOWN_TARGET_AFTER_ACTION"
        if matched is not None:
            after = next(
                item for item in result.perceptions
                if item.observation_id == matched.observation_id
            )
            self.explorer.record_outcome(
                result.sequence,
                target.features,
                command,
                after.features,
            )
            recorded = True
            target_status = "TRACKED"
        elif not result.perceptions:
            target_status = "NO_PERCEPTION"
        elif any(item.status == "AMBIGUOUS" for item in assignments):
            target_status = "AMBIGUOUS"
        self._perceptions = result.perceptions
        self._assignments = assignments
        return ExperimentStep(result, assignments, target_status, recorded)

    def choose_and_step(
        self,
        hypotheses: Iterable[PerceptualHypothesis],
        commands: Iterable[MotorCommand],
        *,
        target_observation_id: str,
    ) -> ExplorationStep:
        """Select using explicit competing hypotheses, then execute the choice."""
        if not self._started:
            raise RuntimeError("call start() before choosing an action")
        choice = self.explorer.choose(hypotheses, commands)
        if choice.command is None:
            return ExplorationStep(choice, None)
        return ExplorationStep(
            choice,
            self.step(choice.command, target_observation_id=target_observation_id),
        )
