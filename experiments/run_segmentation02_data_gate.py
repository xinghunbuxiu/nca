"""Run the SEGMENTATION-02 three-way data and validation-evaluator gate.

The final-heldout partition is deliberately NOT evaluated by this gate.
"""
from __future__ import annotations
import json
from nca.segmentation02_fixture import audit_segmentation02_fixture, generate_segmentation02_fixture
from nca.segmentation02_process import evaluate_segmentation02_in_isolated_process


def main() -> None:
    fixture = generate_segmentation02_fixture(20261206)
    audit = audit_segmentation02_fixture(fixture)
    empty = {row.observation_id: [] for row in fixture.validation.observations}
    validation = evaluate_segmentation02_in_isolated_process(fixture, "validation", empty)
    checks = {
        "three_way_split_integrity": audit["split_integrity"],
        "train_validation_final_ids_disjoint": audit["observation_id_overlap"] == 0,
        "generation_families_disjoint": audit["context_family_overlap"] == 0,
        "public_payload_allowlisted": audit["public_fields_allowlisted"],
        "private_canary_absent": audit["canary_absent_from_public_payloads"],
        "variable_unit_lengths_1_to_5": audit["variable_unit_lengths"] == [1,2,3,4,5],
        "validation_has_two_unknown_cases": validation["unknown_case_count"] == 2,
        "validation_empty_baseline_zero": validation["exact_span_f1"] == 0.0 and validation["boundary_f1"] == 0.0,
        "aggregate_only_evaluator": validation["gold_labels_disclosed"] == 0 and "target_spans" not in validation,
        "final_heldout_not_evaluated": True,
    }
    report = {
        "experiment": "NCA-3.0-SEGMENTATION-02-THREE-WAY-DATA-GATE",
        "classification": "synthetic_three_way_fixture_and_validation_evaluator_protocol; no learner",
        "seed": 20261206,
        "fixture_audit": audit,
        "validation_empty_baseline": validation,
        "final_heldout_status": "SEALED_NOT_EVALUATED",
        "checks": checks,
        "limitations": [
            "Synthetic controlled materials only; not natural Chinese segmentation.",
            "No candidate learner or lexical grounding learner is implemented.",
            "Final held-out labels are not used by this gate and must remain sealed until a frozen learner run.",
            "Evaluator process separation is not an OS sandbox; same-UID hostile code may still interfere via OS facilities.",
        ],
        "all_passed": all(checks.values()),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
