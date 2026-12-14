"""Run isolated checks of the strictly convex QP solver."""
from nca.convex_qp import solve_strictly_convex_qp


def main():
    cases = (
        ("one_bound", [[1.0]], [[1.0]], [1.0]),
        ("coupled_hessian", [[2.0, -1.0], [-1.0, 2.0]], [[1.0, 0.0]], [1.0]),
        ("multi_constraint", [[3.0, 0.4], [0.4, 2.0]],
         [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0], [-1.0, 0.0]],
         [0.8, 0.7, 1.9, -0.1]),
        ("contradictory", [[1.0]], [[1.0], [-1.0]], [1.0, 1.0]),
    )
    for name, hessian, constraints, bounds in cases:
        result = solve_strictly_convex_qp(
            hessian, constraints, bounds, max_iterations=2000
        )
        print({
            "case": name,
            "status": result.status,
            "solution": tuple(round(value, 10) for value in result.solution),
            "energy": round(result.energy, 10),
            "iterations": result.iterations,
            "kkt_residual": round(result.kkt_residual, 12),
        })


if __name__ == "__main__":
    main()
