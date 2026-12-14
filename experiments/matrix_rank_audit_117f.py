from nca.matrix_rank_audit_117f import audit_matrix_rank


def main():
    cases = {
        "full_rank": [[1.0, 0.0], [0.0, 2.0]],
        "rank_deficient": [[1.0, 2.0], [2.0, 4.0]],
        "near_rank_deficient": [[1.0, 0.0], [0.0, 1e-9]],
        "row_scale_imbalance": [[100.0, 0.0], [0.0, 1.0]],
        "zero_matrix": [[0.0, 0.0], [0.0, 0.0]],
    }
    for name, matrix in cases.items():
        r = audit_matrix_rank(matrix, relative_tolerance=1e-10)
        print(f"{name}: singular_values={r.singular_values} rank={r.numerical_rank} "
              f"threshold={r.rank_threshold:.3e} condition={r.condition_number} "
              f"converged={r.converged}")
    for tol in (1e-6, 1e-10, 1e-12):
        r = audit_matrix_rank(cases["near_rank_deficient"], relative_tolerance=tol)
        print(f"near_rank relative_tolerance={tol:g}: rank={r.numerical_rank}")


if __name__ == "__main__":
    main()
