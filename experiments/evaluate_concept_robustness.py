"""Adversarial evaluation of NCA-2.0 concept formation boundaries."""
from __future__ import annotations

import json
import random
from math import sqrt
from pathlib import Path

from nca.concepts import ConceptLearner, Observation


CENTERS = ((0.0, 0.0, 0.0, 0.0),
           (6.0, 0.0, 6.0, 0.0),
           (0.0, 6.0, 6.0, 0.0))


def make_data(centers=CENTERS, per_group=18, sigma=0.4, dimensions=None, seed=11):
    rng = random.Random(seed)
    rows, labels = [], {}
    for group, center in enumerate(centers):
        for index in range(per_group):
            values = tuple(value + rng.gauss(0.0, sigma) for value in center)
            if dimensions is not None:
                values = dimensions(values, rng)
            oid = f"g{group}-{index:02d}"
            rows.append(Observation(oid, values))
            labels[oid] = group
    return rows, labels


def euclidean(left, right):
    return sqrt(sum((a - b) ** 2 for a, b in zip(left, right)))


def pairwise_metrics(clusters, labels):
    known = [oid for oid, label in labels.items() if label is not None]
    owner = {}
    for index, cluster in enumerate(clusters):
        for oid in cluster:
            owner[oid] = index
    for oid in known:
        if oid not in owner:
            owner[oid] = f"unassigned:{oid}"
    tp = fp = fn = 0
    for i, left in enumerate(known):
        for right in known[i + 1:]:
            same_prediction = owner[left] == owner[right]
            same_truth = labels[left] == labels[right]
            if same_prediction and same_truth:
                tp += 1
            elif same_prediction:
                fp += 1
            elif same_truth:
                fn += 1
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {"precision": precision, "recall": recall,
            "true_positive_pairs": tp, "false_positive_pairs": fp,
            "false_negative_pairs": fn}


def learner_clusters(learner):
    return [concept.member_ids for concept in learner.concepts]


def generic_agglomeration(rows, threshold, linkage):
    rows = tuple(sorted(rows, key=lambda row: row.observation_id))
    clusters = [(index,) for index in range(len(rows))]
    while len(clusters) > 1:
        best = None
        for i in range(len(clusters)):
            for j in range(i + 1, len(clusters)):
                left, right = clusters[i], clusters[j]
                if linkage == "single":
                    distance = min(euclidean(rows[a].values, rows[b].values)
                                   for a in left for b in right)
                else:
                    left_center = tuple(sum(rows[a].values[d] for a in left) / len(left)
                                         for d in range(len(rows[0].values)))
                    right_center = tuple(sum(rows[b].values[d] for b in right) / len(right)
                                          for d in range(len(rows[0].values)))
                    distance = euclidean(left_center, right_center)
                key = (distance,
                       tuple(rows[a].observation_id for a in left),
                       tuple(rows[b].observation_id for b in right), i, j)
                if best is None or key < best:
                    best = key
        if best is None or best[0] > threshold:
            break
        _, _, _, i, j = best
        clusters[i] = tuple(sorted((*clusters[i], *clusters[j])))
        clusters.pop(j)
        clusters.sort(key=lambda c: tuple(rows[a].observation_id for a in c))
    return [tuple(rows[i].observation_id for i in cluster)
            for cluster in clusters if len(cluster) >= 3]


def standardize(train, other):
    dimensions = len(train[0].values)
    means = [sum(row.values[d] for row in train) / len(train) for d in range(dimensions)]
    scales = []
    for d in range(dimensions):
        variance = sum((row.values[d] - means[d]) ** 2 for row in train) / len(train)
        scales.append(sqrt(variance) or 1.0)
    def transform(rows):
        return [Observation(row.observation_id,
                            tuple((row.values[d] - means[d]) / scales[d]
                                  for d in range(dimensions)))
                for row in rows]
    return transform(train), transform(other), scales


def heldout_metrics(learner, test, labels, concept_labels):
    total = covered = correct = ambiguous = unknown = 0
    for row in test:
        result = learner.predict(row)
        total += 1
        if result["status"] == "PREDICTED":
            covered += 1
            correct += int(concept_labels[result["concept_id"]] == labels[row.observation_id])
        elif result["status"] == "AMBIGUOUS":
            ambiguous += 1
        else:
            unknown += 1
    return {"total": total, "covered": covered, "coverage": covered / total,
            "correct": correct, "accuracy": correct / total,
            "ambiguous": ambiguous, "unknown": unknown}


def score_learner(learner, labels):
    clusters = learner_clusters(learner)
    concept_labels = {}
    for concept in learner.concepts:
        group_labels = [labels[oid] for oid in concept.member_ids]
        concept_labels[concept.concept_id] = max(set(group_labels), key=group_labels.count)
    return pairwise_metrics(clusters, labels), concept_labels


def main():
    train, labels = make_data()
    learner = ConceptLearner(distance_threshold=2.5, min_support=3)
    learner.fit(train)
    base_metrics, base_concept_labels = score_learner(learner, labels)

    test, test_labels = make_data(per_group=10, sigma=0.4, seed=99)
    base_heldout = heldout_metrics(learner, test, test_labels, base_concept_labels)

    # Measurement scale attack: one channel is magnified 1000x.
    scaled_train = [Observation(r.observation_id,
                                (r.values[0] * 1000.0, *r.values[1:])) for r in train]
    scaled_test = [Observation(r.observation_id,
                               (r.values[0] * 1000.0, *r.values[1:])) for r in test]
    raw_scaled = ConceptLearner(distance_threshold=2.5, min_support=3)
    raw_scaled.fit(scaled_train)
    raw_scale_metrics, raw_scale_labels = score_learner(raw_scaled, labels)
    raw_scale_heldout = heldout_metrics(raw_scaled, scaled_test, test_labels, raw_scale_labels)
    norm_train, norm_test, scales = standardize(scaled_train, scaled_test)
    normalized = ConceptLearner(distance_threshold=2.5, min_support=3)
    normalized.fit(norm_train)
    norm_scale_metrics, norm_scale_labels = score_learner(normalized, labels)
    norm_scale_heldout = heldout_metrics(normalized, norm_test, test_labels, norm_scale_labels)

    # Irrelevant dimensions: append eight independent high-variance noise channels.
    def add_noise(values, rng):
        return (*values, *(rng.gauss(0.0, 4.0) for _ in range(8)))
    noisy_train, noisy_labels = make_data(dimensions=add_noise, seed=21)
    irrelevant = ConceptLearner(distance_threshold=2.5, min_support=3)
    irrelevant.fit(noisy_train)
    irrelevant_metrics, irrelevant_labels = score_learner(irrelevant, noisy_labels)

    # Overlap attack: clusters are close relative to observation noise.
    overlap_centers = ((0.0, 0.0), (2.4, 0.0), (0.0, 2.4))
    overlap_train, overlap_labels = make_data(
        centers=overlap_centers, sigma=0.9, per_group=18, seed=31)
    overlap = ConceptLearner(distance_threshold=2.5, min_support=3)
    overlap.fit(overlap_train)
    overlap_metrics, overlap_concept_labels = score_learner(overlap, overlap_labels)

    # Noise sweep; same geometry and threshold, independent deterministic seeds.
    noise_sweep = []
    for index, sigma in enumerate((0.2, 0.4, 0.7, 1.0, 1.4)):
        rows, row_labels = make_data(sigma=sigma, seed=100 + index)
        model = ConceptLearner(distance_threshold=2.5, min_support=3)
        model.fit(rows)
        metrics, _ = score_learner(model, row_labels)
        noise_sweep.append({"sigma": sigma, "concept_count": len(model.concepts),
                            "unassigned": len(model.unassigned_observation_ids),
                            **metrics})

    # Distribution shift: one latent group moves after training.
    shifted_centers = (CENTERS[0], (10.0, 0.0, 6.0, 0.0), CENTERS[2])
    shifted_test, shifted_labels = make_data(
        centers=shifted_centers, per_group=10, sigma=0.4, seed=55)
    shifted = heldout_metrics(learner, shifted_test, shifted_labels, base_concept_labels)

    # Missingness is deliberately rejected rather than silently imputed.
    try:
        Observation("missing", (0.0, float("nan"), 1.0))
        missing_status = "ACCEPTED_UNEXPECTEDLY"
    except ValueError:
        missing_status = "REJECTED_NONFINITE"

    # Compare linkage choices on the same unmodified training observations.
    single_clusters = generic_agglomeration(train, 2.5, "single")
    centroid_clusters = generic_agglomeration(train, 2.5, "centroid")
    linkage_comparison = {
        "complete_link": {"concept_count": len(learner.concepts), **base_metrics},
        "single_link": {"concept_count": len(single_clusters),
                        **pairwise_metrics(single_clusters, labels)},
        "centroid_link": {"concept_count": len(centroid_clusters),
                          **pairwise_metrics(centroid_clusters, labels)},
    }

    results = {
        "experiment": "NCA-2.0b",
        "dataset": {"base_train_per_group": 18, "base_heldout_per_group": 10,
                    "dimensions": 4, "base_noise_sigma": 0.4,
                    "latent_groups_hidden_from_learner": 3},
        "model": {"algorithm": "complete-link agglomerative clustering",
                  "distance_threshold": 2.5, "min_support": 3,
                  "requested_cluster_count": None},
        "scenarios": {
            "base_control": {"training_pairwise": base_metrics,
                             "heldout": base_heldout,
                             "concept_count": len(learner.concepts)},
            "scale_change": {
                "scale_factor_on_dimension_0": 1000.0,
                "raw": {"training_pairwise": raw_scale_metrics,
                        "heldout": raw_scale_heldout,
                        "concept_count": len(raw_scaled.concepts)},
                "training_only_zscore": {"training_pairwise": norm_scale_metrics,
                                         "heldout": norm_scale_heldout,
                                         "concept_count": len(normalized.concepts),
                                         "scales": scales}},
            "irrelevant_dimensions": {
                "added_dimensions": 8, "noise_sigma": 4.0,
                "training_pairwise": irrelevant_metrics,
                "concept_count": len(irrelevant.concepts),
                "unassigned": len(irrelevant.unassigned_observation_ids)},
            "overlapping_groups": {
                "centers": overlap_centers, "noise_sigma": 0.9,
                "training_pairwise": overlap_metrics,
                "concept_count": len(overlap.concepts),
                "unassigned": len(overlap.unassigned_observation_ids)},
            "noise_sweep": noise_sweep,
            "distribution_shift": {
                "shifted_group_1_center": shifted_centers[1],
                "heldout": shifted},
            "missing_values": {"status": missing_status,
                               "automatic_imputation_supported": False},
            "linkage_comparison": linkage_comparison,
        },
        "claims": {"semantic_understanding_proven": False,
                   "causality_proven": False,
                   "general_intelligence_proven": False},
    }
    # These assertions check the expected boundaries, not that every adversarial
    # scenario succeeds. A failure to handle a case is a research result.
    results["assertions"] = {
        "base_control_remains_strong": base_metrics["precision"] >= 0.95
                                       and base_metrics["recall"] >= 0.85,
        "raw_scale_change_degrades_partition": raw_scale_metrics["recall"] < base_metrics["recall"],
        "normalization_recovers_scale_case": norm_scale_heldout["accuracy"] >= 0.95
                                             and norm_scale_heldout["coverage"] >= 0.95,
        "irrelevant_dimensions_expose_limit": irrelevant_metrics["recall"] < base_metrics["recall"],
        "overlap_does_not_claim_perfect_recovery": overlap_metrics["precision"] < 1.0
                                                   or overlap_metrics["recall"] < 1.0,
        "missing_values_are_explicitly_rejected": missing_status == "REJECTED_NONFINITE",
        "distribution_shift_reduces_coverage": shifted["coverage"] < base_heldout["coverage"],
        "linkage_methods_are_reported": set(linkage_comparison) ==
                                        {"complete_link", "single_link", "centroid_link"},
    }
    results["passed"] = all(results["assertions"].values())
    output = Path("experiments/results/nca_2_0b_adversarial_concepts.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2, sort_keys=True))
    if not results["passed"]:
        raise SystemExit("NCA-2.0b boundary evaluation failed")


if __name__ == "__main__":
    main()
