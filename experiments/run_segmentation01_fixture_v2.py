"""Run SEGMENTATION-01 fixture v2 data gate; no learner is implemented."""
from __future__ import annotations

import json

from nca.segmentation01_fixture_v2 import (
    audit_segmentation01_fixture,
    generate_segmentation01_fixture,
)
from nca.segmentation01_process_v2 import evaluate_segmentation01_in_isolated_process


def main() -> None:
    fixture = generate_segmentation01_fixture(20261205)
    audit = audit_segmentation01_fixture(fixture)
    empty_predictions = {
        row.observation_id: [] for row in fixture.heldout.observations
    }
    baseline = evaluate_segmentation01_in_isolated_process(fixture, empty_predictions)
    report = {
        "experiment": "NCA-3.0-SEGMENTATION-01-FIXTURE-V2-DATA-GATE",
        "classification": "synthetic_fixture_and_aggregate_evaluator_gate; no learner",
        "seed": 20261205,
        "fixture_audit": audit,
        "empty_baseline": baseline,
        "checks": {
            "split_integrity": audit["split_integrity"],
            "public_fields_allowlisted": audit["public_fields_allowlisted"],
            "variable_unit_lengths_cover_1_to_5": (
                audit["variable_known_unit_lengths"] == [1, 2, 3, 4, 5]
            ),
            "unseen_expression_cases_present": (
                audit["heldout_observations"] > 0
                and baseline["unseen_expression_case_count"] == 2
            ),
            "empty_baseline_is_zero": (
                baseline["exact_span_f1"] == 0.0
                and baseline["boundary_f1"] == 0.0
            ),
            "evaluator_does_not_disclose_gold": (
                baseline["gold_labels_disclosed"] == 0
                and "target_spans" not in baseline
            ),
        },
        "limitations": [
            "Synthetic controlled materials only; not natural Chinese segmentation.",
            "No segmentation learner or lexical grounding learner is implemented.",
            "The data gate does not establish learning, understanding, or transfer.",
            "The trusted harness transfers gold only to a separate evaluator worker; this is process separation, not an OS sandbox.",
        ],
    }
    report["all_passed"] = all(report["checks"].values())
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
