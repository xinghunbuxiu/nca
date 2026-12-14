"""Numerical audit of linear half-spaces A x >= b.

This module detects duplicate, dominated and nearly parallel rows. It does
not prove general feasibility, remove constraints, or alter an optimizer.
"""
from dataclasses import dataclass
from math import isfinite, sqrt
from typing import Sequence


@dataclass(frozen=True)
class ConstraintPair:
    first_index: int
    second_index: int
    cosine_similarity: float
    normalized_bound_difference: float


@dataclass(frozen=True)
class LinearConstraintAudit:
    row_norms: tuple[float, ...]
    zero_row_indices: tuple[int, ...]
    exact_duplicate_pairs: tuple[ConstraintPair, ...]
    dominated_pairs: tuple[ConstraintPair, ...]
    near_parallel_pairs: tuple[ConstraintPair, ...]
    opposite_parallel_pairs: tuple[ConstraintPair, ...]


def audit_linear_constraints(
    constraints: Sequence[Sequence[float]],
    bounds: Sequence[float],
    *,
    angular_tolerance: float = 1e-8,
    bound_tolerance: float = 1e-10,
) -> LinearConstraintAudit:
    """Audit row relationships after positive L2 normalization.

    For same-direction rows, the larger normalized lower bound is stronger.
    A weaker row is marked dominated only when directions are within the
    angular tolerance. Near-parallel rows outside the bound tolerance are
    reported separately, never silently merged. Opposite directions are
    reported as interval-like pairs, not classified feasible/infeasible.
    """
    if len(constraints) != len(bounds):
        raise ValueError("constraints and bounds must have equal lengths")
    if not isfinite(float(angular_tolerance)) or not 0.0 < angular_tolerance < 1.0:
        raise ValueError("angular_tolerance must be finite and in (0, 1)")
    if not isfinite(float(bound_tolerance)) or bound_tolerance < 0.0:
        raise ValueError("bound_tolerance must be finite and >= 0")

    dimension = None
    rows = []
    normalized_bounds = []
    norms = []
    zero_rows = []
    for index, row in enumerate(constraints):
        values = tuple(float(value) for value in row)
        if dimension is None:
            dimension = len(values)
            if dimension == 0:
                raise ValueError("constraint rows must be non-empty")
        if len(values) != dimension:
            raise ValueError("all constraint rows must have equal dimension")
        bound = float(bounds[index])
        if any(not isfinite(value) for value in values) or not isfinite(bound):
            raise ValueError("constraint coefficients and bounds must be finite")
        norm = sqrt(sum(value * value for value in values))
        norms.append(norm)
        if norm == 0.0:
            zero_rows.append(index)
            rows.append(None)
            normalized_bounds.append(None)
        else:
            rows.append(tuple(value / norm for value in values))
            normalized_bounds.append(bound / norm)

    exact = []
    dominated = []
    near = []
    opposite = []
    for i in range(len(rows)):
        if rows[i] is None:
            continue
        for j in range(i + 1, len(rows)):
            if rows[j] is None:
                continue
            cosine = sum(a * b for a, b in zip(rows[i], rows[j]))
            cosine = max(-1.0, min(1.0, cosine))
            bound_difference = normalized_bounds[i] - normalized_bounds[j]
            pair = ConstraintPair(i, j, cosine, bound_difference)
            if cosine >= 1.0 - angular_tolerance:
                if abs(bound_difference) <= bound_tolerance:
                    exact.append(pair)
                elif bound_difference > bound_tolerance:
                    dominated.append(pair)  # j is weaker than i
                elif bound_difference < -bound_tolerance:
                    dominated.append(ConstraintPair(j, i, cosine, -bound_difference))
                else:
                    near.append(pair)
            elif cosine <= -1.0 + angular_tolerance:
                opposite.append(pair)
            elif cosine >= 0.0 and 1.0 - cosine <= 100.0 * angular_tolerance:
                near.append(pair)

    return LinearConstraintAudit(
        tuple(norms), tuple(zero_rows), tuple(exact), tuple(dominated),
        tuple(near), tuple(opposite),
    )
