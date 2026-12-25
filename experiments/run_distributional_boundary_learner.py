"""Validation-only comparison for the distributional boundary learner."""
from __future__ import annotations

import json

from nca.distributional_boundary_learner import DistributionalBoundaryLearner
from nca.segmentation02_baselines import frequency_predictions
from nca.segmentation02_fixture import generate_segmentation02_fixture
from nca.segmentation02_process import evaluate_segmentation02_in_isolated_process


def main() -> None:
    fixture = generate_segmentation02_fixture(20261206)
    training = {
        row.observation_id: row.text
        for row in fixture.training.observations
    }
    learner = DistributionalBoundaryLearner(
        min_length=2,
        max_length=5,
        min_occurrences=3,
        min_distinct_observations=2,
        min_cohesion=0.0,
        max_candidates=256,
    )
    candidates = learner.fit(training)
    learner_predictions = {}
    for row in fixture.validation.observations:
        projected = learner.predict_occurrences(row.text, candidates)
        learner_predictions[row.observation_id] = sorted({
            (start, end) for start, end, _ in projected
        })

    baseline_predictions = frequency_predictions(
        fixture.training,
        fixture.validation,
        min_occurrences=4,
        min_observations=2,
        max_length=5,
    )
    learner_metrics = evaluate_segmentation02_in_isolated_process(
        fixture, "validation", learner_predictions
    )
    baseline_metrics = evaluate_segmentation02_in_isolated_process(
        fixture, "validation", baseline_predictions
    )
    report = {
        "experiment": "NCA-3.0-DISTRIBUTIONAL-BOUNDARY-LEARNER-01",
        "classification": "validation_only_synthetic_candidate_boundary_experiment",
        "seed": 20261206,
        "learner": {
            "method": "minimum_split_pmi_plus_left_right_context_entropy",
            "parameters": {
                "min_length": 2,
                "max_length": 5,
                "min_occurrences": 3,
                "min_distinct_observations": 2,
                "min_cohesion": 0.0,
                "max_candidates": 256,
            },
            "candidate_count": len(candidates),
            "top_candidates": [
                {
                    "surface": item.surface,
                    "occurrence_count": item.occurrence_count,
                    "distinct_observation_count": item.distinct_observation_count,
                    "cohesion": item.cohesion,
                    "left_entropy": item.left_entropy,
                    "right_entropy": item.right_entropy,
                    "score": item.score,
                }
                for item in candidates[:20]
            ],
            "metrics": learner_metrics,
        },
        "frequency_baseline": {
            "parameters": {
                "min_occurrences": 4,
                "min_observations": 2,
                "max_length": 5,
            },
            "metrics": baseline_metrics,
        },
        "final_heldout_status": "SEALED_NOT_EVALUATED",
        "limitations": [
            "The fixture is synthetic and cannot establish natural Chinese segmentation.",
            "Candidate boundary discovery is not semantic understanding or lexical grounding.",
            "Overlapping hypotheses are preserved; no single segmentation is committed.",
            "The score is a ranking heuristic, not a probability or calibrated confidence.",
        ],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
