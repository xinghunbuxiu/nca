"""Score candidate inventory coverage on validation; never score final-heldout."""
from __future__ import annotations
import json
from nca.segmentation01_candidate_discovery import discover_expression_candidates
from nca.segmentation03_fixture import generate_segmentation03_fixture,audit_segmentation03_fixture
from nca.segmentation03_process import evaluate_segmentation03_candidate_inventory


def main():
    fixture=generate_segmentation03_fixture(20261207)
    audit=audit_segmentation03_fixture(fixture)
    candidate_result=discover_expression_candidates(
        fixture.training,fixture.validation,min_length=1,max_length=5,
        min_occurrences=3,min_distinct_observations=2,
        min_left_context_diversity=2,min_right_context_diversity=2,
        max_candidates=64,
    )
    empty=evaluate_segmentation03_candidate_inventory(fixture,[])
    candidate=evaluate_segmentation03_candidate_inventory(
        fixture,[c.surface for c in candidate_result.candidates])
    report={
        "experiment":"NCA-3.0-SEGMENTATION-03-CANDIDATE-INVENTORY-GATE-01",
        "classification":"validation_only_candidate_inventory_evaluation; no_segmentation_claim",
        "seed":20261207,
        "fixture_audit":audit,
        "candidate_method":"frozen_SEGMENTATION-01_candidate_discovery_01",
        "candidate_surfaces":[c.surface for c in candidate_result.candidates],
        "empty_inventory_baseline":empty,
        "candidate_inventory_result":candidate,
        "final_heldout_status":"SEALED_NOT_EVALUATED",
        "limitations":[
            "Candidate type coverage is not occurrence segmentation.",
            "A surface may be a valid expression in one context and a cross-boundary substring in another.",
            "The reused candidate generator is a statistical substring method, not semantic learning.",
            "No final-heldout labels or metrics were accessed.",
        ],
    }
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":main()
