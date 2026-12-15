"""Audit positive constraint-row scaling in original physical/numerical units."""
from math import isfinite

from nca.convex_qp import solve_strictly_convex_qp


def _max_abs(values):
    return max((abs(value) for value in values), default=0.0)


def main():
    hessian = [[2.0, 0.0], [0.0, 3.0]]
    constraints = [[1.0, 0.0], [0.0, 1.0]]
    bounds = [1.0, 2.0]
    expected_solution = (1.0, 2.0)
    expected_multipliers = (2.0, 6.0)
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
        (1.0, 1e3),
        (1.0, 1e6),
        (1e-3, 1e3),
        (1e3, 1e-3),
    )

    print("QP row-scaling audit: min 0.5*x'Hx, A*x>=b.")
    print("Reference optimum x=(1,2), original-unit multipliers=(2,6), objective=7.")
    print("Every positive row scale multiplies its A row and bound together.")
    for scales in scales_to_test:
        scaled_a = [
            [scales[i] * value for value in constraints[i]] for i in range(2)
        ]
        scaled_b = [scales[i] * bounds[i] for i in range(2)]
        result = solve_strictly_convex_qp(hessian, scaled_a, scaled_b)
        mapped_multipliers = tuple(
            scales[i] * result.multipliers[i] for i in range(2)
        )
        original_slacks = tuple(
            sum(constraints[i][j] * result.solution[j] for j in range(2)) - bounds[i]
            for i in range(2)
        )
        stationarity = tuple(
            sum(hessian[i][j] * result.solution[j] for j in range(2))
            - sum(mapped_multipliers[k] * constraints[k][i] for k in range(2))
            for i in range(2)
        )
        original_primal_violation = max(
            (max(0.0, -slack) for slack in original_slacks), default=0.0
        )
        original_complementarity = _max_abs(
            mapped_multipliers[i] * original_slacks[i] for i in range(2)
        )
        original_stationarity = _max_abs(stationarity)
        solution_error = _max_abs(
            result.solution[i] - expected_solution[i] for i in range(2)
        )
        objective_error = abs(result.energy - 7.0)
        finite = all(isfinite(value) for value in (
            *result.solution, *result.multipliers, *mapped_multipliers,
            *original_slacks, result.energy, result.kkt_residual,
            original_primal_violation, original_complementarity,
            original_stationarity, solution_error, objective_error,
        ))
        print({
            "row_scales": scales,
            "status": result.status,
            "iterations": result.iterations,
            "solver_reported_kkt_residual_scaled_units": result.kkt_residual,
            "solution": result.solution,
            "mapped_original_multipliers": mapped_multipliers,
            "original_slacks": original_slacks,
            "original_primal_violation": original_primal_violation,
            "original_stationarity_inf": original_stationarity,
            "original_complementarity_inf": original_complementarity,
            "solution_inf_error": solution_error,
            "objective_error": objective_error,
            "all_metrics_finite": finite,
        })


if __name__ == "__main__":
    main()
