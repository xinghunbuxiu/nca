"""Integration of learned regulation with the perception-limited embodied world.

The included feedback adapter uses only tactile contact reports available in
the individual's sensory frame. It is an experimental proxy, not physiology.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from nca.active_exploration import MotorCommand
from nca.embodied_regulation import (
    ActionSelection,
    HomeostaticRegulator,
    MotorCandidate,
)
from nca.embodied_world import Body, EmbodiedWorld, PerceivedObject, WorldStep


@dataclass(frozen=True)
class RegulationFrame:
    world_step: WorldStep
    cue_features: frozenset[str]
    body_signal: tuple[float, ...]


@dataclass(frozen=True)
class RegulationTransition:
    before: RegulationFrame
    selection: ActionSelection
    command: MotorCommand
    after: RegulationFrame
    prediction_error: object | None


class PerceivedContactFeedback:
    """Translate reported tactile contacts into one unlabelled signal dimension."""

    @staticmethod
    def read(perceptions: Iterable[PerceivedObject]) -> tuple[float, ...]:
        # Deliberately count only contacts present in the delivered sensory frame;
        # never read WorldStep.contact_count or simulator object properties.
        return (float(sum(1 for item in perceptions if item.contact)),)


class EmbodiedRegulationExperiment:
    """Run perception -> learned motor choice -> world -> body feedback -> memory."""

    def __init__(
        self,
        world: EmbodiedWorld,
        body: Body,
        regulator: HomeostaticRegulator,
        commands: Iterable[MotorCommand],
    ) -> None:
        if not isinstance(world, EmbodiedWorld) or not isinstance(body, Body):
            raise TypeError("world and body instances are required")
        if not isinstance(regulator, HomeostaticRegulator):
            raise TypeError("regulator is required")
        self.world = world
        self.body = body
        self.regulator = regulator
        self.commands = tuple(commands)
        if not self.commands or any(not isinstance(item, MotorCommand) for item in self.commands):
            raise ValueError("at least one MotorCommand is required")
        if len({item.command_id for item in self.commands}) != len(self.commands):
            raise ValueError("command IDs must be unique")
        self._started = False
        self._frame: RegulationFrame | None = None

    @staticmethod
    def _cue(perceptions: Iterable[PerceivedObject]) -> frozenset[str]:
        return frozenset(feature for item in perceptions for feature in item.features)

    def start(self) -> RegulationFrame:
        if self._started:
            raise RuntimeError("experiment has already started")
        world_step = self.world.execute(
            self.body, MotorCommand("initial-sensory-sample", (0.0, 0.0))
        )
        frame = RegulationFrame(
            world_step,
            self._cue(world_step.perceptions),
            PerceivedContactFeedback.read(world_step.perceptions),
        )
        if not frame.cue_features:
            raise RuntimeError("no perceived cue is available for action selection")
        if len(frame.body_signal) != len(self.regulator.state):
            raise ValueError("regulator state must match feedback adapter dimensions")
        self.regulator.state = frame.body_signal
        self._frame = frame
        self._started = True
        return frame

    def step(self) -> RegulationTransition:
        if not self._started or self._frame is None:
            raise RuntimeError("call start() before step()")
        before = self._frame
        candidates = tuple(
            MotorCandidate(
                command.command_id,
                (command.movement[0], command.movement[1], float(command.contact)),
            )
            for command in self.commands
        )
        selection = self.regulator.select(before.cue_features, candidates)
        command = next(
            item for item in self.commands
            if item.command_id == selection.candidate.signature
        )
        world_step = self.world.execute(self.body, command)
        after = RegulationFrame(
            world_step,
            self._cue(world_step.perceptions),
            PerceivedContactFeedback.read(world_step.perceptions),
        )
        if not after.cue_features:
            # A missing sensory frame is not fabricated into a successful
            # transition. The world still advanced, but no cue-conditioned
            # experience can safely be attributed.
            self._frame = after
            raise RuntimeError("post-action sensory frame is empty; outcome not learned")
        _, error = self.regulator.complete(
            selection, after.body_signal, before.cue_features
        )
        self._frame = after
        return RegulationTransition(before, selection, command, after, error)
