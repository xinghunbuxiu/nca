"""Small-matrix rank and conditioning audit using one-sided Jacobi SVD."""
from dataclasses import dataclass
from math import copysign, isfinite, sqrt
from typing import Sequence


@dataclass(frozen=True)
class MatrixRankAudit:
    rows: int
    columns: int
    singular_values: tuple[float, ...]
    numerical_rank: int
    rank_threshold: float
    relative_tolerance: float
    absolute_tolerance: float
    condition_number: float
    sweeps: int
    converged: bool
    method: str


def _singular_values(matrix: list[list[float]], max_sweeps: int):
    rows, columns = len(matrix), len(matrix[0])
    work = ([[matrix[i][j] for i in range(rows)] for j in range(columns)]
            if rows < columns else [row[:] for row in matrix])
    m, n = len(work), len(work[0])
    eps = 2.220446049250313e-16
    converged = n < 2
    sweeps = 0
    for sweep in range(1, max_sweeps + 1):
        changed = False
        for p in range(n - 1):
            for q in range(p + 1, n):
                alpha = sum(work[i][p] ** 2 for i in range(m))
                beta = sum(work[i][q] ** 2 for i in range(m))
                gamma = sum(work[i][p] * work[i][q] for i in range(m))
                if alpha == 0.0 or beta == 0.0 or abs(gamma) <= 8 * eps * sqrt(alpha * beta):
                    continue
                zeta = (beta - alpha) / (2.0 * gamma)
                t = copysign(1.0, zeta) / (abs(zeta) + sqrt(1.0 + zeta * zeta))
                c, s = 1.0 / sqrt(1.0 + t * t), 0.0
                s = c * t
                for i in range(m):
                    x, y = work[i][p], work[i][q]
                    work[i][p], work[i][q] = c * x - s * y, s * x + c * y
                changed = True
        sweeps = sweep
        if not changed:
            converged = True
            break
    vals = sorted((sqrt(sum(work[i][j] ** 2 for i in range(m))) for j in range(n)), reverse=True)
    return tuple(vals), sweeps, converged


def audit_matrix_rank(matrix: Sequence[Sequence[float]], *, relative_tolerance: float = 1e-12,
                      absolute_tolerance: float = 0.0, max_sweeps: int = 100) -> MatrixRankAudit:
    if not isfinite(float(relative_tolerance)) or relative_tolerance < 0:
        raise ValueError("relative_tolerance must be finite and >= 0")
    if not isfinite(float(absolute_tolerance)) or absolute_tolerance < 0:
        raise ValueError("absolute_tolerance must be finite and >= 0")
    if not isinstance(max_sweeps, int) or isinstance(max_sweeps, bool) or max_sweeps < 1:
        raise ValueError("max_sweeps must be an integer >= 1")
    rows = len(matrix)
    if rows == 0:
        return MatrixRankAudit(0, 0, (), 0, absolute_tolerance, relative_tolerance,
                               absolute_tolerance, 1.0, 0, True, "one-sided Jacobi SVD")
    columns = len(matrix[0])
    if columns == 0 or any(len(row) != columns for row in matrix):
        raise ValueError("matrix must be rectangular with non-empty rows")
    values = [[float(v) for v in row] for row in matrix]
    if any(not isfinite(v) for row in values for v in row):
        raise ValueError("matrix values must be finite")
    scale = max(abs(v) for row in values for v in row)
    if scale == 0:
        singular = (0.0,) * min(rows, columns)
        return MatrixRankAudit(rows, columns, singular, 0, absolute_tolerance,
                               relative_tolerance, absolute_tolerance, float("inf"),
                               0, True, "one-sided Jacobi SVD")
    scaled = [[v / scale for v in row] for row in values]
    sv_scaled, sweeps, converged = _singular_values(scaled, max_sweeps)
    singular = tuple(v * scale for v in sv_scaled)
    if any(not isfinite(v) for v in singular):
        raise ValueError("singular values exceed finite floating-point range")
    largest = singular[0]
    threshold = max(absolute_tolerance, relative_tolerance * max(rows, columns) * largest)
    rank = sum(v > threshold for v in singular)
    condition = (largest / singular[-1]
                 if rank == min(rows, columns) and singular[-1] > 0 else float("inf"))
    return MatrixRankAudit(rows, columns, singular, rank, threshold, relative_tolerance,
                           absolute_tolerance, condition, sweeps, converged,
                           "one-sided Jacobi SVD")
