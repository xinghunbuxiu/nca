"""Run the first NCA raw-expression candidate discovery experiment."""
from __future__ import annotations

import json

from nca.segmentation01_candidate_discovery import discover_expression_candidates
from nca.segmentation01_fixture_v2 import generate_segmentation01_fixture
from nca.segmentation01_process_v2 import evaluate_segmentation01_in_isolated_process


def main() -> None:
    fixture = generate_segmentation01_fixture(20261205)
    result = discover_expression_candidates(
        fixture.training, fixture.heldout,
        min_length=1, max_length=5,
        min_occurrences=3, min_distinct_observations=2,
        min_left_context_diversity=2, min_right_context_diversity=2,
        max_candidates=64,
    )
    metrics = evaluate_segmentation01_in_isolated_process(
        fixture, result.predictions,
    )
    report = {
        "experiment": "NCA-3.0-SEGMENTATION-01-CANDIDATE-DISCOVERY-01",
        "classification": "unsupervised_raw_substring_candidate_discovery; not_semantic_learning",
        "seed": 20261205,
        "training_observations": len(fixture.training.observations),
        "heldout_observations": len(fixture.heldout.observations),
        "parameters": {
            "min_length": 1,
            "max_length": 5,
            "min_occurrences": 3,
            "min_distinct_observations": 2,
            "min_left_context_diversity": 2,
            "min_right_context_diversity": 2,
            "max_candidates": 64,
        },
        "candidate_count": len(result.candidates),
        "candidate_surfaces": [item.surface for item in result.candidates],
        "unknown_case_count": len(result.unknown_reasons),
        "metrics": metrics,
        "limitations": [
            "The algorithm discovers statistical substring candidates, not meanings.",
            "No target dictionary, tokenizer, pretrained model, or gold labels are used by the candidate generator.",
            "Candidate spans are not a final segmentation and may overlap.",
            "Synthetic controlled corpus only; no natural Chinese segmentation claim.",
            "The strongest simple baseline is longest-match F1=0.571; this learner must be judged against it.",
        ],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
