"""Matched descriptive contrasts between directly experienced motor commands.

Only the individual's recorded before/after perceptions are used. A difference
between commands is an observed association, not proof of causation.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from nca.active_exploration import ActionExperience, MotorCommand


@dataclass(frozen=True)
class ActionContrastResult:
    command_a_id: str
    command_b_id: str
    matched_pair_count: int
    mean_outcome_similarity: float
    pair_similarities: tuple[float, ...]
    status: str


def _jaccard(left: frozenset[str], right: frozenset[str]) -> float:
    union = left | right
    return len(left & right) / len(union) if union else 0.0


def compare_matched_action_outcomes(
    experiences: Iterable[ActionExperience],
    command_a: MotorCommand,
    command_b: MotorCommand,
    *,
    minimum_pairs: int = 2,
    similarity_threshold: float = 0.8,
) -> ActionContrastResult:
    """Compare two commands only where their recorded starting perceptions match.

    Experiences are paired one-to-one within identical before-feature sets,
    ordered by sequence. No pair is manufactured across different starting
    perceptual contexts. Similarity is Jaccard overlap of post-action features.
    """
    if not isinstance(command_a, MotorCommand) or not isinstance(command_b, MotorCommand):
        raise TypeError("both commands must be MotorCommand instances")
    if command_a == command_b:
        raise ValueError("commands must be different")
    if not isinstance(minimum_pairs, int) or minimum_pairs < 1:
        raise ValueError("minimum_pairs must be a positive integer")
    if not 0.0 <= similarity_threshold <= 1.0:
        raise ValueError("similarity_threshold must be in [0, 1]")

    items = tuple(experiences)
    if any(not isinstance(item, ActionExperience) for item in items):
        raise TypeError("all experiences must be ActionExperience instances")
    sequences = [item.sequence for item in items]
    if len(set(sequences)) != len(sequences):
        raise ValueError("experience sequences must be unique")

    by_command: dict[MotorCommand, dict[frozenset[str], list[ActionExperience]]] = {
        command_a: {},
        command_b: {},
    }
    for item in items:
        if item.command not in by_command:
            continue
        by_command[item.command].setdefault(item.before_features, []).append(item)

    similarities: list[float] = []
    shared_contexts = sorted(
        set(by_command[command_a]) & set(by_command[command_b]),
        key=lambda features: tuple(sorted(features)),
    )
    for context in shared_contexts:
        left = sorted(by_command[command_a][context], key=lambda item: item.sequence)
        right = sorted(by_command[command_b][context], key=lambda item: item.sequence)
        for first, second in zip(left, right):
            similarities.append(_jaccard(first.after_features, second.after_features))

    count = len(similarities)
    mean = sum(similarities) / count if count else 0.0
    if count < minimum_pairs:
        status = "INSUFFICIENT_MATCHED_EXPERIENCE"
    elif all(value >= similarity_threshold for value in similarities):
        status = "SIMILAR_OBSERVED_OUTCOMES"
    elif all(value < similarity_threshold for value in similarities):
        status = "DIFFERENT_OBSERVED_OUTCOMES"
    else:
        status = "MIXED_OBSERVED_OUTCOMES"

    return ActionContrastResult(
        command_a.command_id,
        command_b.command_id,
        count,
        mean,
        tuple(similarities),
        status,
    )
