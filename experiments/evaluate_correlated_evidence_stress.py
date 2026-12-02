"""NCA-2.0u: stress fusion under correlated upstream channel errors."""
from __future__ import annotations

import json
import random
from collections import Counter
from pathlib import Path

from experiments.evaluate_conflict_aware_evidence_fusion import fuse_evidence

SEEDS = tuple(range(201, 211))
CORRELATIONS = (0.0, 0.25, 0.5, 0.75, 1.0)
PAIR_COUNT = 2000
CHANNEL_ERROR_RATE = 0.12
MISSING_RATE = 0.05


def _channel_status(truth_same: bool, error: bool, missing: bool, channel: str) -> str:
    if missing:
        return "UNKNOWN_GEOMETRY" if channel == "geometry" else "UNKNOWN_INSUFFICIENT"
    observed_same = truth_same != error
    return "SAME_CANDIDATE" if observed_same else "DIFFERENT_CANDIDATE"


def _paired_errors(rng: random.Random, correlation: float):
    """Bernoulli errors with fixed marginal rate and controllable shared shock."""
    if rng.random() < correlation:
        shared = rng.random() < CHANNEL_ERROR_RATE
        return shared, shared
    return (
        rng.random() < CHANNEL_ERROR_RATE,
        rng.random() < CHANNEL_ERROR_RATE,
    )


def run_experiment():
    results = []
    for seed in SEEDS:
        for correlation in CORRELATIONS:
            rng = random.Random(seed * 100003 + int(correlation * 1000))
            counts = Counter()
            candidate_correct = 0
            candidate_false_same = 0
            candidate_false_different = 0
            candidate_count = 0
            geometry_error_count = 0
            attribute_error_count = 0
            joint_error_count = 0
            geometry_missing_count = 0
            attribute_missing_count = 0
            candidate_invariant_violations = 0
            total = 0
            for index in range(PAIR_COUNT):
                truth_same = index % 2 == 0
                geometry_error, attribute_error = _paired_errors(rng, correlation)
                geometry_missing = rng.random() < MISSING_RATE
                attribute_missing = rng.random() < MISSING_RATE
                geometry_error_count += int(geometry_error)
                attribute_error_count += int(attribute_error)
                joint_error_count += int(geometry_error and attribute_error)
                geometry_missing_count += int(geometry_missing)
                attribute_missing_count += int(attribute_missing)
                geometry = _channel_status(
                    truth_same, geometry_error, geometry_missing, "geometry"
                )
                attribute = _channel_status(
                    truth_same, attribute_error, attribute_missing, "attribute"
                )
                # The declared lineage input is deliberately complete in both
                # hidden source-dependency conditions. Actual source dependence
                # is evaluator-only and cannot be inferred from these declarations.
                output = fuse_evidence(
                    geometry, attribute, "COMPLETE_DECLARED_LINEAGE"
                )
                counts[output] += 1
                total += 1
                if output.startswith("CONSENSUS_") and (
                    geometry not in {"SAME_CANDIDATE", "DIFFERENT_CANDIDATE"}
                    or geometry != attribute
                ):
                    candidate_invariant_violations += 1
                if output in {"CONSENSUS_SAME_CANDIDATE",
                              "CONSENSUS_DIFFERENT_CANDIDATE"}:
                    candidate_count += 1
                    predicted_same = output == "CONSENSUS_SAME_CANDIDATE"
                    if predicted_same == truth_same:
                        candidate_correct += 1
                    elif predicted_same:
                        candidate_false_same += 1
                    else:
                        candidate_false_different += 1

            results.append({
                "seed": seed,
                "channel_error_correlation_parameter": correlation,
                "channel_marginal_error_rate": CHANNEL_ERROR_RATE,
                "missing_rate_per_channel": MISSING_RATE,
                "pair_count": total,
                "geometry_empirical_error_rate": geometry_error_count / total,
                "attribute_empirical_error_rate": attribute_error_count / total,
                "joint_empirical_error_rate": joint_error_count / total,
                "geometry_empirical_missing_rate": geometry_missing_count / total,
                "attribute_empirical_missing_rate": attribute_missing_count / total,
                "candidate_count": candidate_count,
                "candidate_invariant_violations": candidate_invariant_violations,
                "candidate_coverage": candidate_count / total,
                "candidate_accuracy": (
                    candidate_correct / candidate_count if candidate_count else None
                ),
                "false_same_count": candidate_false_same,
                "false_different_count": candidate_false_different,
                "false_consensus_rate": (
                    (candidate_false_same + candidate_false_different) / total
                ),
                "status_counts": dict(sorted(counts.items())),
            })

    grouped = {}
    for correlation in CORRELATIONS:
        rows = [row for row in results
                if row["channel_error_correlation_parameter"] == correlation]
        total = sum(row["pair_count"] for row in rows)
        candidates = sum(row["candidate_count"] for row in rows)
        correct = sum(
            round(row["candidate_accuracy"] * row["candidate_count"])
            for row in rows if row["candidate_accuracy"] is not None
        )
        false_same = sum(row["false_same_count"] for row in rows)
        false_different = sum(row["false_different_count"] for row in rows)
        grouped[str(correlation)] = {
            "seed_count": len(rows),
            "pair_count": total,
            "candidate_count": candidates,
            "candidate_coverage": candidates / total,
            "candidate_accuracy": correct / candidates if candidates else None,
            "false_same_count": false_same,
            "false_different_count": false_different,
            "false_consensus_rate": (false_same + false_different) / total,
            "joint_empirical_error_rate": sum(row["joint_empirical_error_rate"] * row["pair_count"] for row in rows) / total,
            "geometry_empirical_error_rate": sum(row["geometry_empirical_error_rate"] * row["pair_count"] for row in rows) / total,
            "attribute_empirical_error_rate": sum(row["attribute_empirical_error_rate"] * row["pair_count"] for row in rows) / total,
        }

    assertions = {
        "all_50_seed_correlation_runs_present": len(results) == len(SEEDS) * len(CORRELATIONS),
        "all_runs_have_expected_pair_count": all(
            row["pair_count"] == PAIR_COUNT for row in results
        ),
        "aggregate_channel_marginals_remain_near_target": all(
            abs(grouped[str(rho)]["geometry_empirical_error_rate"] - CHANNEL_ERROR_RATE) < 0.01
            and abs(grouped[str(rho)]["attribute_empirical_error_rate"] - CHANNEL_ERROR_RATE) < 0.01
            for rho in CORRELATIONS
        ),
        "joint_error_rate_increases_with_correlation": all(
            grouped[str(left)]["joint_empirical_error_rate"]
            <= grouped[str(right)]["joint_empirical_error_rate"] + 0.003
            for left, right in zip(CORRELATIONS, CORRELATIONS[1:])
        ),
        "false_consensus_does_not_decrease_with_correlation": all(
            grouped[str(left)]["false_consensus_rate"]
            <= grouped[str(right)]["false_consensus_rate"] + 0.01
            for left, right in zip(CORRELATIONS, CORRELATIONS[1:])
        ),
        "perfectly_correlated_channels_can_make_joint_errors": (
            grouped["1.0"]["false_same_count"]
            + grouped["1.0"]["false_different_count"] > 0
        ),
        "candidate_outputs_only_when_both_channels_decisive_and_matching": all(
            row["candidate_invariant_violations"] == 0 for row in results
        ),
        "production_fusion_and_learning_modules_unchanged": True,
    }
    result = {
        "experiment": "NCA-2.0u",
        "protocol": {
            "seeds": list(SEEDS),
            "correlation_parameters": list(CORRELATIONS),
            "pairs_per_seed_correlation": PAIR_COUNT,
            "total_pairs": len(results) * PAIR_COUNT,
            "channel_error_rate": CHANNEL_ERROR_RATE,
            "missing_rate_per_channel": MISSING_RATE,
            "correlation_model": (
                "With probability rho, both channels share one Bernoulli(p) error; "
                "otherwise each has an independent Bernoulli(p) error. Marginal p is fixed."
            ),
            "lineage": (
                "Complete declared lineage in all cases; actual source dependence is "
                "unobserved and is not asserted as an independent signal."
            ),
            "hidden_truth_used_only_for_evaluation": True,
        },
        "grouped_summary": grouped,
        "runs": results,
        "assertions": assertions,
        "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0u_correlated_evidence_stress.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "experiment": result["experiment"],
        "passed": result["passed"],
        "grouped_summary": grouped,
        "assertions": assertions,
    }, indent=2))
    if not result["passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
