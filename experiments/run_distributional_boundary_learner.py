"""Exploratory comparison of balanced and unbalanced context entropy."""
from __future__ import annotations

import json

from nca.distributional_boundary_learner import DistributionalBoundaryLearner
from nca.segmentation02_baselines import frequency_predictions
from nca.segmentation02_fixture import generate_segmentation02_fixture
from nca.segmentation02_process import evaluate_segmentation02_in_isolated_process


def evaluate(fixture, training, mode):
    learner = DistributionalBoundaryLearner(
        min_length=2, max_length=5, min_occurrences=3,
        min_distinct_observations=2, min_cohesion=0.0,
        max_candidates=64, context_entropy_mode=mode,
    )
    candidates = learner.fit(training)
    predictions = {
        row.observation_id: sorted({
            (start, end)
            for start, end, _ in learner.predict_occurrences(row.text, candidates)
        })
        for row in fixture.validation.observations
    }
    metrics = evaluate_segmentation02_in_isolated_process(
        fixture, "validation", predictions
    )
    return {
        "method": "minimum_split_pmi_plus_context_entropy",
        "context_entropy_mode": mode,
        "max_candidates": 64,
        "candidate_count": len(candidates),
        "top_candidates": [
            {"surface": item.surface, "score": item.score,
             "left_entropy": item.left_entropy,
             "right_entropy": item.right_entropy,
             "cohesion": item.cohesion}
            for item in candidates[:20]
        ],
        "metrics": metrics,
    }


def main() -> None:
    fixture = generate_segmentation02_fixture(20261206)
    training = {row.observation_id: row.text for row in fixture.training.observations}
    sum_result = evaluate(fixture, training, "sum")
    harmonic_result = evaluate(fixture, training, "harmonic")
    baseline_predictions = frequency_predictions(
        fixture.training, fixture.validation,
        min_occurrences=4, min_observations=2, max_length=5,
    )
    baseline_metrics = evaluate_segmentation02_in_isolated_process(
        fixture, "validation", baseline_predictions
    )
    report = {
        "experiment": "NCA-3.0-DISTRIBUTIONAL-BOUNDARY-LEARNER-02",
        "classification": "exploratory_validation_only_synthetic_comparison",
        "seed": 20261206,
        "controlled_comparison": {
            "fixed_parameters": {
                "min_length": 2, "max_length": 5,
                "min_occurrences": 3, "min_distinct_observations": 2,
                "min_cohesion": 0.0, "max_candidates": 64,
            },
            "sum_entropy": sum_result,
            "harmonic_entropy": harmonic_result,
        },
        "frequency_baseline": {
            "parameters": {"min_occurrences": 4, "min_observations": 2, "max_length": 5},
            "metrics": baseline_metrics,
        },
        "final_heldout_status": "SEALED_NOT_EVALUATED",
        "limitations": [
            "Synthetic validation only; no claim of natural Chinese competence.",
            "This evaluates boundary proposal ranking, not semantic understanding.",
            "The harmonic mean penalizes imbalance but does not establish lexical validity.",
            "Exploratory comparison; no confirmatory inference or parameter selection claim.",
        ],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
