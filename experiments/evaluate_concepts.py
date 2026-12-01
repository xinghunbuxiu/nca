"""Controlled NCA-2.0a evaluation: unlabeled observations to concepts."""
from __future__ import annotations

import json
import random
from dataclasses import fields
from pathlib import Path

from nca.concepts import ConceptLearner, Observation


CENTERS = (
    (0.0, 0.0, 0.0, 0.0),
    (6.0, 0.0, 6.0, 0.0),
    (0.0, 6.0, 6.0, 0.0),
)


def make_training(seed: int = 42):
    rng = random.Random(seed)
    observations = []
    hidden_groups = {}
    for group, center in enumerate(CENTERS):
        for index in range(20):
            observation_id = f"g{group}-{index:02d}"
            values = tuple(value + rng.gauss(0.0, 0.4) for value in center)
            observations.append(Observation(observation_id, values))
            hidden_groups[observation_id] = group
    outliers = (
        (20.0, 20.0, 20.0, 20.0),
        (-20.0, 15.0, 0.0, 15.0),
        (15.0, -20.0, 15.0, 0.0),
        (0.0, 0.0, 20.0, -20.0),
    )
    for index, values in enumerate(outliers):
        observation_id = f"outlier-{index}"
        observations.append(Observation(observation_id, values))
        hidden_groups[observation_id] = None
    return observations, hidden_groups


def pairwise_metrics(assignments, hidden_groups):
    ids = [item for item in assignments if hidden_groups[item] is not None]
    tp = fp = fn = 0
    for index, left in enumerate(ids):
        for right in ids[index + 1:]:
            predicted_same = assignments[left] == assignments[right]
            actual_same = hidden_groups[left] == hidden_groups[right]
            if predicted_same and actual_same:
                tp += 1
            elif predicted_same:
                fp += 1
            elif actual_same:
                fn += 1
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {"true_positive_pairs": tp, "false_positive_pairs": fp,
            "false_negative_pairs": fn, "precision": precision, "recall": recall}


def main():
    train, hidden = make_training()
    learner = ConceptLearner(distance_threshold=2.5, min_support=3)
    concepts = learner.fit(train)

    assignments = {
        observation_id: concept.concept_id
        for concept in concepts
        for observation_id in concept.member_ids
    }
    clustering = pairwise_metrics(assignments, hidden)
    concept_group = {}
    for concept in concepts:
        labels = [hidden[member] for member in concept.member_ids]
        concept_group[concept.concept_id] = max(set(labels), key=labels.count)

    rng = random.Random(99)
    total = covered = correct = 0
    for group, center in enumerate(CENTERS):
        for index in range(10):
            values = tuple(value + rng.gauss(0.0, 0.4) for value in center)
            prediction = learner.predict(Observation(f"test-{group}-{index}", values))
            total += 1
            is_covered = prediction["status"] == "PREDICTED"
            covered += int(is_covered)
            correct += int(is_covered and concept_group[prediction["concept_id"]] == group)

    expected_membership = {concept.member_ids for concept in concepts}
    reversed_model = ConceptLearner(distance_threshold=2.5, min_support=3)
    reversed_membership = {concept.member_ids for concept in reversed_model.fit(list(reversed(train)))}
    shuffled = list(train)
    random.Random(7).shuffle(shuffled)
    shuffled_model = ConceptLearner(distance_threshold=2.5, min_support=3)
    shuffled_membership = {concept.member_ids for concept in shuffled_model.fit(shuffled)}

    novel = learner.predict(Observation("novel", (100.0, -100.0, 100.0, -100.0)))
    assigned_count = len(assignments)
    total_pairs = assigned_count * (assigned_count - 1) // 2
    actual_positive_pairs = (
        clustering["true_positive_pairs"] + clustering["false_negative_pairs"]
    )
    one_cluster = {
        "precision": actual_positive_pairs / total_pairs if total_pairs else 0.0,
        "recall": 1.0 if actual_positive_pairs else 0.0,
    }
    results = {
        "experiment": "NCA-2.0a",
        "dataset": {
            "type": "synthetic numeric observations",
            "training_group_observations": 60,
            "training_outliers": 4,
            "held_out_observations": 30,
            "dimensions": 4,
            "noise_sigma": 0.4,
            "latent_groups_hidden_from_learner": 3,
            "learner_receives_labels": False,
        },
        "model": {
            "algorithm": "deterministic complete-link agglomerative clustering",
            "distance_threshold": learner.distance_threshold,
            "min_support": learner.min_support,
            "requested_cluster_count": None,
            "max_observations": learner.max_observations,
        },
        "outcomes": {
            "concept_count": len(concepts),
            "concept_supports": sorted(concept.support for concept in concepts),
            "unassigned_training_observations": len(learner.unassigned_observation_ids),
            "training_pairwise": clustering,
            "held_out": {
                "total": total,
                "covered": covered,
                "coverage": covered / total,
                "correct": correct,
                "accuracy": correct / total,
            },
            "order_stability": {
                "reversed_input_same_partition": reversed_membership == expected_membership,
                "shuffled_input_same_partition": shuffled_membership == expected_membership,
            },
            "novel_observation_status": novel["status"],
            "single_cluster_baseline": one_cluster,
        },
        "assertions": {
            "forms_three_concepts_without_requested_count": len(concepts) == 3,
            "recovers_expected_supports": sorted(c.support for c in concepts) == [20, 20, 20],
            "training_pairwise_precision_is_one": clustering["precision"] == 1.0,
            "training_pairwise_recall_is_one": clustering["recall"] == 1.0,
            "beats_single_cluster_baseline": clustering["precision"] > one_cluster["precision"],
            "held_out_coverage_is_one": covered == total,
            "held_out_accuracy_is_one": correct == total,
            "input_order_does_not_change_partition": reversed_membership == expected_membership and shuffled_membership == expected_membership,
            "four_outliers_remain_unassigned": len(learner.unassigned_observation_ids) == 4,
            "far_novel_observation_is_unknown": novel["status"] == "UNKNOWN",
            "observation_schema_has_no_label_field": {field.name for field in fields(Observation)} == {"observation_id", "values"},
        },
        "claims": {
            "semantic_understanding_proven": False,
            "causality_proven": False,
            "general_intelligence_proven": False,
        },
    }
    results["passed"] = all(results["assertions"].values())
    if not results["passed"]:
        raise SystemExit("NCA-2.0a evaluation failed")
    output = Path("experiments/results/nca_2_0a_unsupervised_concepts.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
