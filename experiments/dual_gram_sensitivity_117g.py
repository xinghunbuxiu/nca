"""Compare constraint-matrix and dual-Gram conditioning for near-dependent rows."""
from nca.matrix_rank_audit_117f import audit_matrix_rank


def _gram_for_identity_hessian(rows):
    return [[sum(a * b for a, b in zip(left, right)) for right in rows]
            for left in rows]


def main():
    print("H=I; G=A H^-1 A^T=A A^T. This is a spectral sensitivity illustration,")
    print("not a QP solve and not an infeasibility test.")
    for epsilon in (1e-1, 1e-2, 1e-3, 1e-4, 1e-5):
        constraints = [[1.0, 0.0], [1.0, epsilon]]
        a_report = audit_matrix_rank(constraints, relative_tolerance=1e-14)
        gram = _gram_for_identity_hessian(constraints)
        g_report = audit_matrix_rank(gram, relative_tolerance=1e-14)
        ratio = (g_report.condition_number /
                 (a_report.condition_number ** 2)
                 if a_report.condition_number not in (0.0, float("inf")) else float("nan"))
        print({
            "epsilon": epsilon,
            "A_singular_values": a_report.singular_values,
            "A_condition": a_report.condition_number,
            "G_singular_values": g_report.singular_values,
            "G_condition": g_report.condition_number,
            "G_condition_over_A_condition_squared": ratio,
            "G_converged": g_report.converged,
        })


if __name__ == "__main__":
    main()
