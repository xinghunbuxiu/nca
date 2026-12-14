"""Measure QP dual-coordinate sensitivity under near-dependent and scaled rows."""
from nca.convex_qp import solve_strictly_convex_qp
from nca.matrix_rank_audit_117f import audit_matrix_rank


def main():
    hessian = [[1.0, 0.0], [0.0, 1.0]]
    print("Known-feasible family: x>=1 and x+epsilon*y>=1+epsilon.")
    print("A not_converged result is an iteration outcome, not an infeasibility certificate.")
    for epsilon in (0.3, 0.2, 0.1, 0.05, 0.02, 0.01):
        constraints = [[1.0, 0.0], [1.0, epsilon]]
        spectrum = audit_matrix_rank(constraints, relative_tolerance=1e-14)
        result = solve_strictly_convex_qp(
            hessian, constraints, [1.0, 1.0 + epsilon],
            tolerance=1e-8, max_iterations=20000,
        )
        print({
            "epsilon": epsilon,
            "A_condition": spectrum.condition_number,
            "status": result.status,
            "iterations": result.iterations,
            "kkt_residual": result.kkt_residual,
            "solution": result.solution,
            "primal_slacks": result.slacks,
        })

    print("Equivalent feasible constraints under positive row scaling.")
    base = solve_strictly_convex_qp(
        [[2.0, 0.0], [0.0, 3.0]], [[1.0, 0.0], [0.0, 1.0]], [1.0, 2.0]
    )
    scaled = solve_strictly_convex_qp(
        [[2.0, 0.0], [0.0, 3.0]], [[1000.0, 0.0], [0.0, 0.01]], [1000.0, 0.02]
    )
    print({"base_status": base.status, "scaled_status": scaled.status,
           "base_solution": base.solution, "scaled_solution": scaled.solution,
           "base_multipliers": base.multipliers, "scaled_multipliers": scaled.multipliers})

    print("Known contradictory pair; status must not be interpreted as a certificate.")
    contradictory = solve_strictly_convex_qp(
        hessian, [[1.0, 0.0], [-1.0, 0.0]], [1.0, 1.0], max_iterations=500
    )
    print({"status": contradictory.status, "iterations": contradictory.iterations,
           "kkt_residual": contradictory.kkt_residual,
           "message": contradictory.message})


if __name__ == "__main__":
    main()
