"""Run the first raw-text proposer on train and score inventory on validation only."""
from __future__ import annotations

import json
import sys

from nca.segmentation03_fixture import (
    generate_segmentation03_fixture, audit_segmentation03_fixture,
)
from nca.segmentation03_learner_process import run_proposal_learner
from nca.segmentation03_process import evaluate_segmentation03_candidate_inventory


def main():
    fixture = generate_segmentation03_fixture(20261207)
    observations = {
        row.observation_id: row.text
        for row in fixture.training.observations
    }
    result = run_proposal_learner(
        observations,
        [sys.executable, "-m", "nca.segmentation03_candidate_proposer_worker"],
    )
    surfaces = [row["surface"] for row in result["validated_proposal"]["candidates"]]
    empty = evaluate_segmentation03_candidate_inventory(fixture, [])
    scored = evaluate_segmentation03_candidate_inventory(fixture, surfaces)
    report = {
        "experiment": "NCA-3.0-SEGMENTATION-03-RAW-PROPOSER-VALIDATION-01",
        "classification": "raw_substring_candidate_proposal; validation_inventory_only",
        "fixture_audit": audit_segmentation03_fixture(fixture),
        "learner_id": result["validated_proposal"]["learner_id"],
        "input_digest": result["validated_proposal"]["input_digest"],
        "candidate_count": len(surfaces),
        "candidate_surfaces": surfaces,
        "occurrence_count": result["validated_proposal"]["occurrence_count"],
        "evidence_count": result["validated_proposal"]["evidence_count"],
        "empty_inventory_baseline": empty,
        "validation_inventory_result": scored,
        "final_heldout_status": "SEALED_NOT_EVALUATED",
        "limitations": [
            "The proposer enumerates substrings and ranks recurrence/context diversity.",
            "It does not infer word meaning, syntax, or semantic concepts.",
            "Candidate inventory scoring does not evaluate occurrence segmentation.",
            "No held-out feedback or gold labels are exposed to the learner.",
            "This is the first executable proposer, not an autonomous cognitive learner.",
        ],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
