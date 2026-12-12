"""Randomized, matched-start trials using fresh embodied environments.

The experiment harness is external to the individual. It assigns action order,
but the individual receives only the ordinary sensory frames and motor commands.
A pair is comparable only when its recorded starting perceptual features match.
"""
from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Callable

from nca.active_exploration import MotorCommand
from nca.embodied_experiment import EmbodiedExperiment


@dataclass(frozen=True)
class ControlledActionTrial:
    pair_index: int
    order_position: int
    command_id: str
    start_features: frozenset[str]
    outcome_features: frozenset[str] | None
    tracked: bool


@dataclass(frozen=True)
class ControlledActionStudy:
    seed: int
    pair_count: int
    trials: tuple[ControlledActionTrial, ...]
    first_command_counts: tuple[tuple[str, int], ...]


def run_randomized_matched_trials(
    experiment_factory: Callable[[], EmbodiedExperiment],
    command_a: MotorCommand,
    command_b: MotorCommand,
    *,
    pair_count: int,
    seed: int,
    target_index: int = 0,
) -> ControlledActionStudy:
    """Run each command once per pair in separate fresh experiments.

    Within each pair, command order is randomized. Across pairs, the number of
    A-first and B-first pairs is balanced as closely as possible. Each trial
    must use a fresh EmbodiedExperiment from the factory. The harness selects
    a target only by its index in the initial sensory frame, never by world ID.

    The factory is responsible for recreating matched experimental conditions.
    This function can verify matched *perceived* starting features afterwards,
    but cannot inspect or certify simulator-only state.
    """
    if not callable(experiment_factory):
        raise TypeError("experiment_factory must be callable")
    if not isinstance(command_a, MotorCommand) or not isinstance(command_b, MotorCommand):
        raise TypeError("commands must be MotorCommand instances")
    if command_a == command_b or command_a.command_id == command_b.command_id:
        raise ValueError("commands must be distinct and have distinct IDs")
    if not isinstance(pair_count, int) or pair_count < 1:
        raise ValueError("pair_count must be a positive integer")
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    if not isinstance(target_index, int) or target_index < 0:
        raise ValueError("target_index must be a non-negative integer")

    rng = random.Random(seed)
    first_orders = [0] * ((pair_count + 1) // 2) + [1] * (pair_count // 2)
    rng.shuffle(first_orders)

    trials: list[ControlledActionTrial] = []
    created_experiments: list[EmbodiedExperiment] = []
    first_counts = {command_a.command_id: 0, command_b.command_id: 0}

    for pair_index, first_order in enumerate(first_orders):
        order = (
            (command_a, command_b)
            if first_order == 0
            else (command_b, command_a)
        )
        first_counts[order[0].command_id] += 1

        for order_position, command in enumerate(order):
            experiment = experiment_factory()
            if not isinstance(experiment, EmbodiedExperiment):
                raise TypeError("factory must return EmbodiedExperiment instances")
            if any(experiment is previous for previous in created_experiments):
                raise ValueError("factory must return a fresh experiment for every trial")
            created_experiments.append(experiment)

            initial = experiment.start()
            if target_index >= len(initial.perceptions):
                raise ValueError("target_index is outside the initial sensory frame")
            target = initial.perceptions[target_index]
            result = experiment.step(
                command, target_observation_id=target.observation_id
            )
            experience = (
                experiment.explorer.experiences[-1]
                if result.experience_recorded
                else None
            )
            trials.append(
                ControlledActionTrial(
                    pair_index=pair_index,
                    order_position=order_position,
                    command_id=command.command_id,
                    start_features=frozenset(target.features),
                    outcome_features=(
                        experience.after_features if experience is not None else None
                    ),
                    tracked=experience is not None,
                )
            )

    return ControlledActionStudy(
        seed=seed,
        pair_count=pair_count,
        trials=tuple(trials),
        first_command_counts=tuple(sorted(first_counts.items())),
    )
