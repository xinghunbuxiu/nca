"""Controlled evaluator for NCA-3.0 COGNITION-FOUNDATION-02.

Latent motif identities and spans are returned separately by the generator.
Only Observation objects are passed to the candidate discoverer.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from nca.cognition import Observation
from nca.candidate_discovery import CandidateDiscoveryConfig, discover_candidates

SEED = 20261204
TRAIN_COUNT = 48
HELDOUT_COUNT = 24
MOTIF_COUNT = 8
SUPPORT_THRESHOLDS = (2, 3, 4, 5, 6)
def config_for_support(min_distinct_observations):
    return CandidateDiscoveryConfig(
        min_length=3, max_length=3, min_occurrences=2, context_window=2,
        min_distinct_observations=min_distinct_observations,
    )


def _motif_bank(seed: int) -> tuple[str, ...]:
    rng = random.Random(seed)
    bank = set()
    while len(bank) < MOTIF_COUNT:
        bank.add("".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(3)))
    return tuple(sorted(bank))


def make_split(seed: int, count: int, motifs: tuple[str, ...], split: str):
    """Return raw observations and evaluator-only gold spans."""
    rng = random.Random(seed)
    observations = []
    gold = set()
    for index in range(count):
        chosen = [rng.choice(motifs) for _ in range(4)]
        pieces = [rng.choice("abcdefghijklmnopqrstuvwxyz")]
        for motif in chosen:
            pieces.extend([motif, rng.choice("-/:_.")])
        pieces.append(rng.choice("abcdefghijklmnopqrstuvwxyz"))
        content = "".join(pieces)
        oid = f"{split}-{index:03d}"
        observations.append(Observation.create(oid, content, f"synthetic-{split}"))
        cursor = 1
        for motif in chosen:
            gold.add((oid, cursor, cursor + len(motif), motif))
            cursor += len(motif) + 1
    return tuple(observations), gold


def score(observations, gold, min_distinct_observations=2):
    candidates = discover_candidates(observations, config_for_support(min_distinct_observations))
    predicted = {
        (occ.observation_id, occ.start, occ.end, candidate.value)
        for candidate in candidates
        for occ in candidate.occurrences
    }
    true_positive = len(predicted & gold)
    precision = true_positive / len(predicted) if predicted else 0.0
    recall = true_positive / len(gold) if gold else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "candidate_count": len(candidates),
        "predicted_occurrence_count": len(predicted),
        "gold_occurrence_count": len(gold),
        "true_positive_occurrence_count": true_positive,
        "false_positive_occurrence_count": len(predicted - gold),
        "missed_gold_occurrence_count": len(gold - predicted),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "distinct_context_diagnostics": sum(
            c.distinct_left_contexts + c.distinct_right_contexts for c in candidates
        ),
    }


def _negative_control(observations, min_distinct_observations=2):
    rng = random.Random(SEED + 99)
    shuffled = []
    for row in observations:
        chars = list(row.content)
        rng.shuffle(chars)
        shuffled.append(Observation.create(
            f"negative-{row.observation_id}", "".join(chars), f"negative-{row.source_id}"
        ))
    candidates = discover_candidates(shuffled, config_for_support(min_distinct_observations))
    return {
        "candidate_count": len(candidates),
        "occurrence_count": sum(c.occurrence_count for c in candidates),
        "interpretation": "randomized-character control; no semantic labels are supplied",
    }


def run_experiment():
    motifs = _motif_bank(SEED)
    train, train_gold = make_split(SEED + 1, TRAIN_COUNT, motifs, "train")
    heldout, heldout_gold = make_split(SEED + 2, HELDOUT_COUNT, motifs, "heldout")
    train_result = score(train, train_gold, 2)
    heldout_result = score(heldout, heldout_gold, 2)
    support_sweep = []
    for threshold in SUPPORT_THRESHOLDS:
        support_sweep.append({
            "min_distinct_observations": threshold,
            "train": score(train, train_gold, threshold),
            "heldout": score(heldout, heldout_gold, threshold),
            "negative_control": _negative_control(train, threshold),
        })
    result = {
        "experiment": "COGNITION-FOUNDATION-02",
        "status": "CONTROLLED_SYNTHETIC_BASELINE",
        "seed": SEED,
        "protocol": {
            "train_observation_count": TRAIN_COUNT,
            "heldout_observation_count": HELDOUT_COUNT,
            "latent_motif_count": MOTIF_COUNT,
            "motif_length": 3,
            "discoverer_receives_gold_labels": False,
            "gold_labels_used_only_by_evaluator": True,
            "train_and_heldout_generators_use_distinct_seeds": True,
            "candidate_rule": "repeated exact 3-character substring, minimum 2 occurrences, plus independent-observation support threshold sweep",
            "independent_observation_support_thresholds": list(SUPPORT_THRESHOLDS),
            "context_windows_are_diagnostic_only": True,
            "frequency_baseline_equivalent_to_current_discoverer": True,
        },
        "train": train_result,
        "heldout": heldout_result,
        "negative_control": _negative_control(train, 2),
        "independent_support_sweep": support_sweep,
        "limitations": [
            "Synthetic motifs are deliberately repeated; this is not natural-language learning.",
            "The detector remains a repeated-substring frequency baseline; independent observation support is a provenance/replication filter, not semantic context understanding.",
            "Context windows are recorded but do not yet change candidate selection.",
            "No claim of word discovery, meaning, concepts, language understanding, or transfer to real text.",
        ],
    }
    result["execution_passed"] = (
        train_result["gold_occurrence_count"] > 0
        and heldout_result["gold_occurrence_count"] > 0
        and all(item["train"]["candidate_count"] >= 0 for item in support_sweep)
    )
    result["quality_assessment"] = "LOW_PRECISION_BASELINE_REQUIRES_FURTHER_FILTERING"
    out = Path("experiments/results/nca_3_0_cognition_foundation_02.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "experiment": result["experiment"],
        "execution_passed": result["execution_passed"],
        "quality_assessment": result["quality_assessment"],
        "train": train_result,
        "heldout": heldout_result,
        "negative_control": result["negative_control"],
        "independent_support_sweep": support_sweep,
    }, indent=2))
    if not result["execution_passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
