"""Independent, row-scaling-invariant KKT residual audit for convex QPs.

Problem convention: minimize 0.5*x.T*H*x subject to A*x >= b,
with nonnegative multipliers and stationarity H*x - A.T*lambda = 0.
This module audits a candidate; it does not solve or certify infeasibility.
"""
from dataclasses import dataclass
from math import isfinite, sqrt
from typing import Sequence


@dataclass(frozen=True)
class QPKKTAudit:
    primal_feasibility: float
    dual_feasibility: float
    stationarity: float
    complementarity: float
    max_normalized_residual: float
    primal_row_residuals: tuple[float, ...]
    complementarity_row_residuals: tuple[float, ...]


def audit_qp_kkt(
    hessian: Sequence[Sequence[float]],
    constraints: Sequence[Sequence[float]],
    bounds: Sequence[float],
    solution: Sequence[float],
    multipliers: Sequence[float],
) -> QPKKTAudit:
    """Return dimensionless KKT residuals invariant to positive row scaling.

    For each row, primal slack is normalized by ||A_i||_2*max(1,||x||_inf)
    + |b_i|. Complementarity uses the invariant product lambda_i*slack_i
    and a matching row-scale-invariant denominator. Stationarity is
    normalized by max(1,||H*x||_inf,||A.T*lambda||_inf).

    This is a numerical diagnostic, not a rigorous forward-error bound.
    """
    n = len(hessian)
    m = len(constraints)
    if n == 0 or any(len(row) != n for row in hessian):
        raise ValueError("hessian must be a non-empty square matrix")
    if len(bounds) != m or len(multipliers) != m:
        raise ValueError("constraints, bounds and multipliers must have equal row counts")
    if len(solution) != n:
        raise ValueError("solution must match hessian dimension")

    H = tuple(tuple(float(v) for v in row) for row in hessian)
    if any(len(row) != n for row in constraints):
        raise ValueError("each constraint row must match hessian dimension")
    A = tuple(tuple(float(v) for v in row) for row in constraints)
    b = tuple(float(v) for v in bounds)
    x = tuple(float(v) for v in solution)
    lam = tuple(float(v) for v in multipliers)
    values = [v for row in H for v in row]
    values += [v for row in A for v in row]
    values += list(b) + list(x) + list(lam)
    if any(not isfinite(v) for v in values):
        raise ValueError("all QP audit inputs must be finite")

    x_scale = max(1.0, *(abs(v) for v in x))
    hx = tuple(sum(H[i][j] * x[j] for j in range(n)) for i in range(n))
    at_lam = tuple(
        sum(A[k][i] * lam[k] for k in range(m)) for i in range(n)
    )
    stationarity_scale = max(
        1.0, *(abs(v) for v in hx), *(abs(v) for v in at_lam)
    )
    stationarity = max(
        (abs(hx[i] - at_lam[i]) for i in range(n)), default=0.0
    ) / stationarity_scale

    primal_rows = []
    complementarity_rows = []
    dual_violation = 0.0
    for i in range(m):
        row_norm = sqrt(sum(v * v for v in A[i]))
        slack = sum(A[i][j] * x[j] for j in range(n)) - b[i]
        row_scale = row_norm * x_scale + abs(b[i])
        if row_scale == 0.0:
            primal_rows.append(0.0 if slack >= 0.0 else float("inf"))
        else:
            primal_rows.append(max(0.0, -slack) / row_scale)

        comp_scale = max(1.0, abs(lam[i]) * row_scale)
        complementarity_rows.append(abs(lam[i] * slack) / comp_scale)
        dual_violation = max(
            dual_violation,
            max(0.0, -lam[i]) * row_norm / stationarity_scale,
        )

    primal = max(primal_rows, default=0.0)
    dual = dual_violation
    complementarity = max(complementarity_rows, default=0.0)
    maximum = max(primal, dual, stationarity, complementarity)
    return QPKKTAudit(
        primal, dual, stationarity, complementarity, maximum,
        tuple(primal_rows), tuple(complementarity_rows),
    )
