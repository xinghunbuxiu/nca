"""Measure row-scaling sensitivity on a coupled, analytically solved QP."""
from math import sqrt

from nca.convex_qp import solve_strictly_convex_qp

H = [[2.0, 0.8], [0.8, 1.5]]
A = [[1.0, 0.0], [1.0, 1.0]]
B = [1.0, 2.0]
X_STAR = (1.0, 1.0)
LAMBDA_STAR = (0.5, 2.3)


def _inf(values):
    return max((abs(value) for value in values), default=0.0)


def _run(scales):
    scaled_a = [[scales[i] * value for value in A[i]] for i in range(2)]
    scaled_b = [scales[i] * B[i] for i in range(2)]
    result = solve_strictly_convex_qp(
        H, scaled_a, scaled_b, tolerance=1e-10, max_iterations=100000
    )
    mapped = tuple(scales[i] * result.multipliers[i] for i in range(2))
    slacks = tuple(
        sum(A[i][j] * result.solution[j] for j in range(2)) - B[i]
        for i in range(2)
    )
    stationarity = tuple(
        sum(H[i][j] * result.solution[j] for j in range(2))
        - sum(mapped[k] * A[k][i] for k in range(2))
        for i in range(2)
    )
    complementarity = tuple(mapped[i] * slacks[i] for i in range(2))
    objective = 0.5 * sum(
        result.solution[i] * H[i][j] * result.solution[j]
        for i in range(2) for j in range(2)
    )
    return {
        "row_scales": scales,
        "status": result.status,
        "iterations": result.iterations,
        "solver_reported_residual_scaled_units": result.kkt_residual,
        "solution": result.solution,
        "solution_inf_error": _inf(result.solution[i] - X_STAR[i] for i in range(2)),
        "scaled_multipliers": result.multipliers,
        "mapped_original_multipliers": mapped,
        "original_multiplier_inf_error": _inf(mapped[i] - LAMBDA_STAR[i] for i in range(2)),
        "original_slacks": slacks,
        "original_primal_violation": max((max(0.0, -v) for v in slacks), default=0.0),
        "original_stationarity_inf": _inf(stationarity),
        "original_complementarity_inf": _inf(complementarity),
        "objective": objective,
        "objective_error": abs(objective - 2.65),
        "dual_gram_off_diagonal": sum(
            A[0][k] * (1.0 if k == 0 else 0.0) for k in range(2)
        ),
    }


def main():
    print("Coupled reference QP: min 0.5*x'Hx, A*x>=b.")
    print("H=[[2,.8],[.8,1.5]], A=[[1,0],[1,1]], b=[1,2].")
    print("Analytic x*=(1,1), lambda_original=(0.5,2.3), objective=2.65.")
    print("Each positive scale multiplies one A row and its bound together.")
    scales_to_test = (
        (1.0, 1.0),
        (1e-6, 1.0),
        (1e-3, 1.0),
        (1e-1, 1.0),
        (1e1, 1.0),
        (1e3, 1.0),
        (1e6, 1.0),
        (1.0, 1e-6),
        (1.0, 1e-3),
        (1.0, 1e-1),
        (1.0, 1e1),
        (1.0, 1e3),
        (1.0, 1e6),
        (1e-3, 1e3),
        (1e3, 1e-3),
    )
    for scales in scales_to_test:
        print(_run(scales))


if __name__ == "__main__":
    main()
