"""Small standard-library solver for strictly convex linearly constrained QPs.

Minimize 0.5 * x.T @ H @ x subject to A @ x >= b.
This is an experimental dual-coordinate solver, not a production optimizer.
"""
from dataclasses import dataclass
from math import isfinite
from typing import Sequence


@dataclass(frozen=True)
class QPSolveResult:
    status: str
    solution: tuple[float, ...]
    multipliers: tuple[float, ...]
    slacks: tuple[float, ...]
    energy: float
    iterations: int
    kkt_residual: float
    message: str


def _cholesky(matrix: Sequence[Sequence[float]]) -> list[list[float]]:
    n = len(matrix)
    lower = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            value = float(matrix[i][j]) - sum(
                lower[i][k] * lower[j][k] for k in range(j)
            )
            if i == j:
                if not isfinite(value) or value <= 0.0:
                    raise ValueError("hessian must be finite and positive definite")
                lower[i][j] = value ** 0.5
            else:
                lower[i][j] = value / lower[j][j]
    return lower


def _solve_cholesky(
    lower: Sequence[Sequence[float]], right_hand_side: Sequence[float]
) -> tuple[float, ...]:
    n = len(lower)
    forward = [0.0] * n
    for i in range(n):
        forward[i] = (
            float(right_hand_side[i])
            - sum(lower[i][j] * forward[j] for j in range(i))
        ) / lower[i][i]
    result = [0.0] * n
    for i in range(n - 1, -1, -1):
        result[i] = (
            forward[i]
            - sum(lower[j][i] * result[j] for j in range(i + 1, n))
        ) / lower[i][i]
    return tuple(result)


def solve_strictly_convex_qp(
    hessian: Sequence[Sequence[float]],
    constraints: Sequence[Sequence[float]],
    bounds: Sequence[float],
    *,
    tolerance: float = 1e-10,
    max_iterations: int = 20000,
) -> QPSolveResult:
    """Solve min 0.5*x'Hx subject to A*x >= b using dual coordinate ascent.

    A finite iteration limit is mandatory. General infeasibility is not
    inferred from non-convergence; only an impossible zero-row constraint is
    certified as infeasible by this implementation.
    """
    n = len(hessian)
    if n == 0 or any(len(row) != n for row in hessian):
        raise ValueError("hessian must be a non-empty square matrix")
    if len(constraints) != len(bounds):
        raise ValueError("constraints and bounds must have equal lengths")
    if not isfinite(float(tolerance)) or tolerance <= 0.0:
        raise ValueError("tolerance must be finite and > 0")
    if not isinstance(max_iterations, int) or isinstance(max_iterations, bool) or max_iterations < 1:
        raise ValueError("max_iterations must be an integer >= 1")

    H = [[float(value) for value in row] for row in hessian]
    if any(not isfinite(value) for row in H for value in row):
        raise ValueError("hessian values must be finite")
    symmetry_scale = max(1.0, *(abs(value) for row in H for value in row))
    for i in range(n):
        for j in range(i):
            if abs(H[i][j] - H[j][i]) > tolerance * symmetry_scale:
                raise ValueError("hessian must be symmetric")
            average = 0.5 * (H[i][j] + H[j][i])
            H[i][j] = H[j][i] = average

    A = []
    for row in constraints:
        if len(row) != n:
            raise ValueError("each constraint row must match hessian dimension")
        values = tuple(float(value) for value in row)
        if any(not isfinite(value) for value in values):
            raise ValueError("constraint coefficients must be finite")
        A.append(values)
    b = tuple(float(value) for value in bounds)
    if any(not isfinite(value) for value in b):
        raise ValueError("constraint bounds must be finite")

    lower = _cholesky(H)
    m = len(A)
    if m == 0:
        return QPSolveResult("solved", (0.0,) * n, (), (), 0.0, 0, 0.0,
                             "Unconstrained strictly convex minimum.")

    inverse_rows = []
    for row in A:
        if max((abs(value) for value in row), default=0.0) == 0.0:
            if any(value > tolerance for value in (b[len(inverse_rows)],)):
                zeros = (0.0,) * n
                return QPSolveResult(
                    "infeasible", zeros, (0.0,) * m, tuple(-v for v in b),
                    0.0, 0, max(b[len(inverse_rows)], 0.0),
                    "A zero constraint row requires a strictly positive bound.",
                )
            inverse_rows.append((0.0,) * n)
        else:
            inverse_rows.append(_solve_cholesky(lower, row))

    gram = [[sum(A[i][k] * inverse_rows[j][k] for k in range(n))
             for j in range(m)] for i in range(m)]
    for i in range(m):
        if not isfinite(gram[i][i]) or gram[i][i] < 0.0:
            raise ValueError("constraint metric is numerically invalid")
        if gram[i][i] == 0.0 and b[i] > 0.0:
            zeros = (0.0,) * n
            return QPSolveResult(
                "infeasible", zeros, (0.0,) * m, tuple(-v for v in b),
                0.0, 0, b[i],
                "A zero constraint row requires a strictly positive bound.",
            )

    multipliers = [0.0] * m
    solution = [0.0] * n
    slacks = [-value for value in b]
    converged = False
    iterations = 0
    max_delta = float("inf")

    for iterations in range(1, max_iterations + 1):
        max_delta = 0.0
        for j in range(m):
            if gram[j][j] == 0.0:
                continue
            updated = max(0.0, multipliers[j] - slacks[j] / gram[j][j])
            delta = updated - multipliers[j]
            if delta == 0.0:
                continue
            multipliers[j] = updated
            max_delta = max(max_delta, abs(delta))
            direction = inverse_rows[j]
            for k in range(n):
                solution[k] += delta * direction[k]
            for i in range(m):
                slacks[i] += delta * gram[i][j]

        scale = max(
            1.0,
            *(abs(value) for value in b),
            *(abs(value) for value in solution),
            *(abs(value) for value in multipliers),
        )
        primal_error = max((max(0.0, -value) for value in slacks), default=0.0)
        complementarity = max(
            (abs(multipliers[i] * slacks[i]) for i in range(m)), default=0.0
        )
        stationarity = max(
            abs(
                sum(H[i][j] * solution[j] for j in range(n))
                - sum(multipliers[k] * A[k][i] for k in range(m))
            )
            for i in range(n)
        )
        if (
            primal_error <= tolerance * scale
            and complementarity <= tolerance * scale * scale
            and stationarity <= tolerance * scale
            and max_delta <= tolerance * scale
        ):
            converged = True
            break

    energy = 0.5 * sum(
        solution[i] * H[i][j] * solution[j]
        for i in range(n) for j in range(n)
    )
    residual = max(
        max((max(0.0, -value) for value in slacks), default=0.0),
        max((abs(multipliers[i] * slacks[i]) for i in range(m)), default=0.0),
        max(
            abs(
                sum(H[i][j] * solution[j] for j in range(n))
                - sum(multipliers[k] * A[k][i] for k in range(m))
            )
            for i in range(n)
        ),
    )
    if converged:
        status = "solved"
        message = "Dual coordinate ascent satisfied primal, dual, stationarity and complementarity checks."
    else:
        status = "not_converged"
        message = "Iteration limit reached; infeasibility is not inferred from non-convergence."
    return QPSolveResult(
        status, tuple(solution), tuple(multipliers), tuple(slacks),
        energy, iterations, residual, message,
    )
