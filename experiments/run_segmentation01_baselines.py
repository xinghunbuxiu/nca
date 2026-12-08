"""Evaluate simple non-learning baselines on the frozen SEGMENTATION-01 v2 split."""
from __future__ import annotations

import json

from nca.segmentation01_baselines import (
    empty_baseline, fixed_length_baseline, frequency_baseline,
    longest_match_baseline,
)
from nca.segmentation01_fixture_v2 import generate_segmentation01_fixture
from nca.segmentation01_process_v2 import evaluate_segmentation01_in_isolated_process


def main() -> None:
    fixture = generate_segmentation01_fixture(20261205)
    methods = {
        "empty": empty_baseline(fixture),
        "frequency_min4_occurrences_min2_observations": frequency_baseline(
            fixture, min_total_occurrences=4, min_distinct_observations=2,
        ),
        "fixed_length_2": fixed_length_baseline(fixture, length=2),
        "longest_match_min3_occurrences_min2_observations": longest_match_baseline(
            fixture, min_total_occurrences=3, min_distinct_observations=2,
        ),
    }
    results = {
        name: evaluate_segmentation01_in_isolated_process(fixture, predictions)
        for name, predictions in methods.items()
    }
    report = {
        "experiment": "NCA-3.0-SEGMENTATION-01-V2-BASELINES",
        "classification": "simple_nonlearning_baseline_comparison; no_nca_learner",
        "seed": 20261205,
        "training_observations": len(fixture.training.observations),
        "heldout_observations": len(fixture.heldout.observations),
        "parameters_frozen": {
            "frequency": {"min_total_occurrences": 4, "min_distinct_observations": 2},
            "fixed_length": {"length": 2},
            "longest_match": {"min_total_occurrences": 3, "min_distinct_observations": 2},
        },
        "results": results,
        "limitations": [
            "Baselines are simple substring heuristics, not learning systems.",
            "Synthetic controlled corpus only; not natural Chinese segmentation.",
            "No candidate learner is implemented or evaluated in this experiment.",
            "Do not tune parameters against held-out gold.",
        ],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
