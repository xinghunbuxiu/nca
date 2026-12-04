"""Source-diversity stress test for COGNITION-FOUNDATION-02.

The discoverer sees raw observations and source IDs only. Hidden motif spans
remain in evaluator-owned structures and are never passed to the discoverer.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from nca.cognition import Observation
from nca.candidate_discovery import CandidateDiscoveryConfig, discover_candidates

SEED = 20261205
TRAIN_COUNT = 48
HELDOUT_COUNT = 24
MOTIF_COUNT = 8
SOURCE_COUNT = 8
SOURCE_SUPPORT_THRESHOLDS = tuple(range(1, SOURCE_COUNT + 1))


def _motif_bank(seed: int):
    rng = random.Random(seed)
    bank = set()
    while len(bank) < MOTIF_COUNT:
        bank.add("".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(3)))
    return tuple(sorted(bank))


def make_split(seed, count, motifs, split):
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
        source_id = f"{split}-source-{index % SOURCE_COUNT}"
        observations.append(Observation.create(oid, content, source_id))
        cursor = 1
        for motif in chosen:
            gold.add((oid, cursor, cursor + len(motif), motif))
            cursor += len(motif) + 1
    return tuple(observations), gold


def score(observations, gold, min_distinct_sources):
    config = CandidateDiscoveryConfig(
        min_length=3, max_length=3, min_occurrences=2, context_window=2,
        min_distinct_observations=2,
        min_distinct_sources=min_distinct_sources,
    )
    candidates = discover_candidates(observations, config)
    predicted = {
        (occ.observation_id, occ.start, occ.end, candidate.value)
        for candidate in candidates
        for occ in candidate.occurrences
    }
    tp = len(predicted & gold)
    precision = tp / len(predicted) if predicted else 0.0
    recall = tp / len(gold) if gold else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "candidate_count": len(candidates),
        "predicted_occurrence_count": len(predicted),
        "gold_occurrence_count": len(gold),
        "true_positive_occurrence_count": tp,
        "false_positive_occurrence_count": len(predicted - gold),
        "missed_gold_occurrence_count": len(gold - predicted),
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }


def negative_control(observations, min_distinct_sources):
    rng = random.Random(SEED + 99)
    shuffled = []
    for row in observations:
        chars = list(row.content)
        rng.shuffle(chars)
        shuffled.append(Observation.create(
            f"negative-{row.observation_id}", "".join(chars), row.source_id
        ))
    result = score(shuffled, set(), min_distinct_sources)
    return {
        "candidate_count": result["candidate_count"],
        "occurrence_count": result["predicted_occurrence_count"],
    }


def copied_source_attack():
    clones = tuple(
        Observation.create(f"clone-{i}", "qzx-qzx", f"claimed-source-{i}")
        for i in range(SOURCE_COUNT)
    )
    base = CandidateDiscoveryConfig(
        min_length=3, max_length=3, min_occurrences=2, context_window=0,
        min_distinct_observations=2, min_distinct_sources=5,
        min_distinct_content_hashes=1,
    )
    guarded = CandidateDiscoveryConfig(
        min_length=3, max_length=3, min_occurrences=2, context_window=0,
        min_distinct_observations=2, min_distinct_sources=5,
        min_distinct_content_hashes=2,
    )
    return {
        "claimed_source_count": len({row.source_id for row in clones}),
        "distinct_content_hash_count": len({row.content_sha256 for row in clones}),
        "candidate_count_without_content_diversity_guard": len(discover_candidates(clones, base)),
        "candidate_count_with_content_diversity_guard": len(discover_candidates(clones, guarded)),
    }


def run_experiment():
    motifs = _motif_bank(SEED)
    train, train_gold = make_split(SEED + 1, TRAIN_COUNT, motifs, "train")
    heldout, heldout_gold = make_split(SEED + 2, HELDOUT_COUNT, motifs, "heldout")
    sweep = []
    for threshold in SOURCE_SUPPORT_THRESHOLDS:
        sweep.append({
            "min_distinct_sources": threshold,
            "train": score(train, train_gold, threshold),
            "heldout": score(heldout, heldout_gold, threshold),
            "negative_control": negative_control(train, threshold),
        })
    copy_attack = copied_source_attack()
    result = {
        "experiment": "COGNITION-FOUNDATION-02-SOURCE-DIVERSITY",
        "seed": SEED,
        "protocol": {
            "train_observation_count": TRAIN_COUNT,
            "heldout_observation_count": HELDOUT_COUNT,
            "source_count_per_split": SOURCE_COUNT,
            "observations_per_source_train": TRAIN_COUNT // SOURCE_COUNT,
            "latent_motif_count": MOTIF_COUNT,
            "motif_length": 3,
            "discoverer_receives_gold_labels": False,
            "gold_labels_used_only_by_evaluator": True,
            "train_heldout_seeds_are_distinct": True,
            "minimum_distinct_observations": 2,
            "source_support_thresholds": list(SOURCE_SUPPORT_THRESHOLDS),
        },
        "sweep": sweep,
        "copied_source_attack": copy_attack,
        "limitations": [
            "Source IDs are synthetic partitions from one generator, not independent real-world authorities.",
            "The generator deliberately repeats motifs; this is not natural-language learning.",
            "Source diversity is provenance diversity, not semantic agreement or truth.",
            "Exact content hashes detect byte-identical copied observations only; they do not detect paraphrase or shared templates.",
            "No claim of word discovery, concept formation, language understanding, or open-domain transfer.",
        ],
        "execution_passed": len(sweep) == SOURCE_COUNT and all(
            row["train"]["gold_occurrence_count"] > 0
            and row["heldout"]["gold_occurrence_count"] > 0
            for row in sweep
        ),
    }
    out = Path("experiments/results/nca_3_0_cognition_foundation_02_source_diversity.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "experiment": result["experiment"],
        "execution_passed": result["execution_passed"],
        "sweep": sweep,
        "copied_source_attack": copy_attack,
    }, indent=2))
    if not result["execution_passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
