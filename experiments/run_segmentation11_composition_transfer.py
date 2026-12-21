"""Frozen SEG-11 composition-transfer development experiment.

The proposer receives only opaque observation IDs and raw sentence strings.
Fixture construction metadata is validated for split isolation, not passed to it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from experiments.segmentation11_sequence_dependence import (
    run_sequence_dependence_diagnostic,
)


DEFAULT_INPUT = Path("data/seg11_composition_transfer_fixture_v1.jsonl")


def load_fixture(path: Path) -> tuple[dict[str, str], dict[str, str], dict]:
    training: dict[str, str] = {}
    targets: dict[str, str] = {}
    train_families: set[str] = set()
    target_families: set[str] = set()
    raw_digest = hashlib.sha256(path.read_bytes()).hexdigest()

    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        oid, split, family, sentence = (
            row.get("id"), row.get("split"),
            row.get("source_family_id"), row.get("sentence"),
        )
        if not isinstance(oid, str) or not oid:
            raise ValueError(f"line {line_number}: invalid id")
        if split not in {"train", "test"}:
            raise ValueError(f"line {line_number}: invalid split")
        if not isinstance(family, str) or not family:
            raise ValueError(f"line {line_number}: invalid source family")
        if not isinstance(sentence, str) or not sentence:
            raise ValueError(f"line {line_number}: invalid sentence")
        destination = training if split == "train" else targets
        families = train_families if split == "train" else target_families
        if oid in training or oid in targets:
            raise ValueError(f"line {line_number}: duplicate observation id")
        if family in train_families or family in target_families:
            raise ValueError(f"line {line_number}: duplicate source family")
        destination[oid] = sentence
        families.add(family)

    if not training or not targets:
        raise ValueError("both train and test splits must be non-empty")
    overlap = train_families & target_families
    if overlap:
        raise ValueError(f"source family leakage: {sorted(overlap)}")
    manifest = {
        "dataset_id": "SEG11-COMPOSITION-TRANSFER-AUTHORED-01",
        "evidence_class": "PROJECT_AUTHORED_DEVELOPMENT_ONLY",
        "raw_file_sha256": raw_digest,
        "training_observation_count": len(training),
        "target_observation_count": len(targets),
        "training_source_family_count": len(train_families),
        "target_source_family_count": len(target_families),
        "source_family_overlap_count": 0,
        "generator_fields": ["observation_id", "raw_sentence"],
        "source_family_ids_passed_to_generator": False,
        "target_text_used_for_candidate_generation": False,
        "gold_boundaries_or_labels_passed_to_generator": False,
    }
    return training, targets, manifest


def render_report(result: dict) -> str:
    observed = result["observed"]
    null = result["null_control"]["scalar_distributions"]
    lines = [
        "# SEGMENTATION-11 Composition Transfer — Development Run 01",
        "",
        "**Evidence class:** project-authored controlled fixture only.",
        "**Claim boundary:** not natural-language validation, wordhood, semantic understanding, or accuracy.",
        "",
        f"- Fixture SHA-256: `{result['source']['raw_file_sha256']}`",
        f"- Input manifest SHA-256: `{result['input_manifest_sha256']}`",
        f"- Training observations/families: {result['source']['training_observation_count']}/{result['source']['training_source_family_count']}",
        f"- Target observations/families: {result['source']['target_observation_count']}/{result['source']['target_source_family_count']}",
        f"- Train/target family overlap: {result['source']['source_family_overlap_count']}",
        f"- Null replicates: {result['null_control']['seed_count']}",
        "",
        "## Observed candidate transfer",
        "",
        f"- Candidates retained: {observed['candidate_count']}",
        f"- Multi-codepoint candidates: {observed['multi_codepoint_candidate_count']}",
        f"- Target candidate occurrences: {observed['target_occurrence_count']}",
        f"- Target adjacent candidate pairs: {observed['target_adjacent_candidate_pair_count']}",
        f"- Target pairs unseen as adjacent in training: {observed['target_unseen_adjacent_candidate_pair_count']}",
        f"- Targets with no proposal: {observed['no_proposal_target_count']}",
        "",
        "| Measure | Observed | Null min | Null median | Null max |",
        "|---|---:|---:|---:|---:|",
    ]
    for field, label in (
        ("candidate_count", "Candidates retained"),
        ("multi_codepoint_candidate_count", "Multi-codepoint candidates"),
        ("target_candidate_surface_count", "Target candidate surfaces"),
        ("target_occurrence_count", "Target candidate occurrences"),
        ("target_adjacent_candidate_pair_count", "Adjacent target candidate pairs"),
        ("target_unseen_adjacent_candidate_pair_count", "Unseen adjacent target pairs"),
        ("no_proposal_target_count", "Targets with no proposal"),
    ):
        d = null[field]
        lines.append(
            f"| {label} | {observed[field]} | {d['min']} | {d['median']} | {d['max']} |"
        )
    lines.extend([
        "",
        "## Candidate inventory",
        "",
        "| Surface | Length | Training occurrences | Distinct observations | Left contexts | Right contexts |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for row in observed["candidate_inventory"]:
        lines.append(
            f"| {row['surface']} | {row['codepoint_length']} | "
            f"{row['training_occurrence_count']} | "
            f"{row['distinct_training_observation_count']} | "
            f"{row['left_context_diversity']} | {row['right_context_diversity']} |"
        )
    lines.extend(["", "## Held-out adjacency observations", ""])
    for row in observed["target_adjacencies"]:
        left, right = row["left"], row["right"]
        status = "seen" if row["seen_adjacent_in_training"] else "UNSEEN"
        lines.append(
            f"- {row['observation_id']}: {left['surface']} + {right['surface']} — {status}"
        )
    lines.extend([
        "",
        "## Interpretation",
        "",
        "This controlled fixture was deliberately authored so recurring two-codepoint units occur in varied training contexts while held-out strings combine them in pairs not present as adjacent training pairs. The generator sees only raw training strings and opaque IDs. Target strings are used only for frozen-candidate projection.",
        "",
        "A successful unseen-pair projection demonstrates only that this proposer can project recurring surface hypotheses into a deliberately constructed recombination fixture. It does not establish that these are linguistic units, that a natural language learner would discover them, or that semantic understanding has occurred.",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument(
        "--output", type=Path,
        default=Path("experiments/results/seg11_composition_transfer_01.json"),
    )
    parser.add_argument(
        "--report", type=Path,
        default=Path("experiments/results/seg11_composition_transfer_01.md"),
    )
    args = parser.parse_args()

    training, targets, source = load_fixture(args.input)
    result = run_sequence_dependence_diagnostic(
        training,
        targets,
        seeds=tuple(range(32)),
        min_length=2,
        max_length=2,
        min_occurrences=3,
        min_distinct_observations=3,
        min_left_context_diversity=2,
        min_right_context_diversity=2,
        max_candidates=64,
    )
    result["source"] = source
    result["experiment_label"] = "FROZEN_COMPOSITION_TRANSFER_DEVELOPMENT_01"
    result["claim_boundary"] = (
        "AUTHORED_FIXTURE_ONLY_SURFACE_REUSE_NOT_LINGUISTIC_VALIDITY"
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    args.report.write_text(render_report(result), encoding="utf-8", newline="\n")
    print(json.dumps({
        "output": str(args.output),
        "report": str(args.report),
        "candidate_count": result["observed"]["candidate_count"],
        "multi_codepoint_candidate_count": result["observed"]["multi_codepoint_candidate_count"],
        "target_occurrence_count": result["observed"]["target_occurrence_count"],
        "unseen_adjacent_pair_count": result["observed"]["target_unseen_adjacent_candidate_pair_count"],
        "null_replicates": result["null_control"]["seed_count"],
    }, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
