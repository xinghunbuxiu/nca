"""Demonstrate duplicate, dominated, near-parallel and opposing half-spaces."""
from nca.linear_constraint_audit import audit_linear_constraints


def main():
    rows = [
        [1.0, 0.0, 0.0],
        [2.0, 0.0, 0.0],       # same half-space direction, weaker normalized bound
        [1.0, 1e-5, 0.0],      # nearly parallel, distinct row
        [-1.0, 0.0, 0.0],      # opposite direction
        [0.0, 0.0, 0.0],       # requires separate zero-row feasibility handling
    ]
    report = audit_linear_constraints(rows, [1.0, 1.0, 1.2, -0.5, 0.0])
    print({
        "row_norms": report.row_norms,
        "zero_rows": report.zero_row_indices,
        "exact_duplicate_pairs": [(p.first_index, p.second_index) for p in report.exact_duplicate_pairs],
        "dominated_pairs_stronger_then_weaker": [(p.first_index, p.second_index) for p in report.dominated_pairs],
        "near_parallel_pairs": [(p.first_index, p.second_index) for p in report.near_parallel_pairs],
        "opposite_parallel_pairs": [(p.first_index, p.second_index) for p in report.opposite_parallel_pairs],
        "feasibility_decided": False,
        "constraints_removed": 0,
    })


if __name__ == "__main__":
    main()
