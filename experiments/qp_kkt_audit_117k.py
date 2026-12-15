"""Compare raw solver stopping with independent normalized KKT audit."""
from nca.convex_qp import solve_strictly_convex_qp
from nca.qp_kkt_audit import audit_qp_kkt

H = [[2.0, 0.8], [0.8, 1.5]]
A = [[1.0, 0.0], [1.0, 1.0]]
B = [1.0, 2.0]


def main():
    print("117-K: independent dimensionless KKT audit; solver unchanged.")
    for scales in (
        (1.0, 1.0), (1e-3, 1.0), (1e3, 1.0), (1e6, 1.0),
        (1.0, 1e-3), (1.0, 1e3), (1.0, 1e6),
        (1e-3, 1e3), (1e3, 1e-3),
    ):
        a = [[scales[i] * value for value in A[i]] for i in range(2)]
        b = [scales[i] * B[i] for i in range(2)]
        result = solve_strictly_convex_qp(
            H, a, b, tolerance=1e-10, max_iterations=100000
        )
        audit_scaled = audit_qp_kkt(H, a, b, result.solution, result.multipliers)
        original_multipliers = tuple(
            scales[i] * result.multipliers[i] for i in range(2)
        )
        audit_original = audit_qp_kkt(
            H, A, B, result.solution, original_multipliers
        )
        print({
            "row_scales": scales,
            "solver_status": result.status,
            "iterations": result.iterations,
            "solver_raw_residual": result.kkt_residual,
            "audit_scaled": audit_scaled,
            "audit_original": audit_original,
        })


if __name__ == "__main__":
    main()
