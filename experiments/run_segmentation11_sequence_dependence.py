"""Run the frozen SEG-11 sequence-dependence diagnostic on the authored P1 corpus.

Only id, split, and sentence fields are passed to the proposer. Gold labels and
phenomenon metadata are deliberately ignored. Output is development evidence only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from experiments.segmentation11_sequence_dependence import (
    run_sequence_dependence_diagnostic,
)


def load_text_splits(path: Path) -> tuple[dict[str, str], dict[str, str]]:
    training: dict[str, str] = {}
    targets: dict[str, str] = {}
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        # Deliberately whitelist only the raw observation fields.
        observation_id = row.get("id")
        split = row.get("split")
        sentence = row.get("sentence")
        if not isinstance(observation_id, str) or not observation_id:
            raise ValueError(f"line {line_number}: invalid observation id")
        if split not in {"train", "test"}:
            raise ValueError(f"line {line_number}: split must be train or test")
        if not isinstance(sentence, str) or not sentence:
            raise ValueError(f"line {line_number}: sentence must be non-empty text")
        destination = training if split == "train" else targets
        if observation_id in training or observation_id in targets:
            raise ValueError(f"line {line_number}: duplicate observation id")
        destination[observation_id] = sentence
    if not training or not targets:
        raise ValueError("both train and test splits must be non-empty")
    return training, targets


def render_report(result: dict) -> str:
    observed = result["observed"]
    null = result["null_control"]["scalar_distributions"]
    lines = [
        "# SEGMENTATION-11 Sequence-Dependence P1 Development Run",
        "",
        "**Evidence class:** project-authored development corpus only.",
        "**Claim boundary:** this is not natural-language validation, segmentation accuracy, or proof of lexicality.",
        "",
        f"- Input manifest SHA-256: `{result['input_manifest_sha256']}`",
        f"- Training observations: {result['training_observation_count']}",
        f"- Held-out target observations: {result['target_observation_count']}",
        f"- Null replicates: {result['null_control']['seed_count']}",
        f"- Effective shuffle replicates: {result['null_control']['effective_shuffle_replicate_count']}",
        f"- No-op shuffle replicates: {result['null_control']['no_op_replicate_count']}",
        f"- Eligible candidates before cap: {observed['eligible_candidate_count_before_cap']}",
        f"- Candidates retained: {observed['candidate_count']}",
        f"- Multi-codepoint candidates: {observed['multi_codepoint_candidate_count']}",
        f"- Held-out candidate occurrences: {observed['target_occurrence_count']}",
        f"- Targets with no proposal: {observed['no_proposal_target_count']}",
        f"- Held-out adjacent candidate pairs: {observed['target_adjacent_candidate_pair_count']}",
        f"- Held-out unseen adjacent candidate pairs: {observed['target_unseen_adjacent_candidate_pair_count']}",
        "",
        "## Observed versus frequency-preserving null",
        "",
        "| Measure | Observed | Null min | Null median | Null max |",
        "|---|---:|---:|---:|---:|",
    ]
    for field, label in (
        ("eligible_candidate_count_before_cap", "Eligible candidates before cap"),
        ("candidate_count", "Candidates retained"),
        ("multi_codepoint_candidate_count", "Multi-codepoint candidates"),
        ("target_candidate_surface_count", "Target candidate surfaces"),
        ("target_occurrence_count", "Target occurrences"),
        ("new_target_context_occurrence_count", "Occurrences in unseen local contexts"),
        ("target_adjacent_candidate_pair_count", "Adjacent target pairs"),
        ("target_unseen_adjacent_candidate_pair_count", "Unseen adjacent target pairs"),
        ("no_proposal_target_count", "Targets with no proposal"),
        ("changed_observation_count", "Training observations changed by null shuffle"),
        ("changed_codepoint_count", "Training code-point positions changed by null shuffle"),
    ):
        distribution = null.get(field)
        if distribution is None:
            continue
        lines.append(
            f"| {label} | {observed.get(field, 'n/a')} | "
            f"{distribution['min']} | {distribution['median']} | {distribution['max']} |"
        )
    lines.extend([
        "",
        "## Candidate inventory",
        "",
        "| Surface | Code-point length | Training occurrences | Distinct training observations | Left contexts | Right contexts |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for candidate in observed["candidate_inventory"]:
        lines.append(
            f"| {candidate['surface']} | {candidate['codepoint_length']} | "
            f"{candidate['training_occurrence_count']} | "
            f"{candidate['distinct_training_observation_count']} | "
            f"{candidate['left_context_diversity']} | "
            f"{candidate['right_context_diversity']} |"
        )
    sensitivity = result["exploratory_threshold_sensitivity"]
    sensitivity_observed = sensitivity["observed"]
    lines.extend([
        "",
        "## Exploratory multi-codepoint sensitivity (not the primary endpoint)",
        "",
        f"- Minimum candidate length: {sensitivity['configuration']['min_length']} code points",
        f"- Minimum occurrences: {sensitivity['configuration']['min_occurrences']}",
        f"- Candidates retained: {sensitivity_observed['candidate_count']}",
        f"- Multi-codepoint candidates: {sensitivity_observed['multi_codepoint_candidate_count']}",
        f"- Held-out occurrences: {sensitivity_observed['target_occurrence_count']}",
        f"- Unseen adjacent candidate pairs: {sensitivity_observed['target_unseen_adjacent_candidate_pair_count']}",
        "",
        "| Measure | Observed | Null min | Null median | Null max |",
        "|---|---:|---:|---:|---:|",
    ])
    for field, label in (
        ("candidate_count", "Candidates retained"),
        ("multi_codepoint_candidate_count", "Multi-codepoint candidates"),
        ("target_occurrence_count", "Target occurrences"),
        ("target_unseen_adjacent_candidate_pair_count", "Unseen adjacent target pairs"),
    ):
        distribution = sensitivity["null_control"]["scalar_distributions"][field]
        lines.append(
            f"| {label} | {sensitivity_observed[field]} | "
            f"{distribution['min']} | {distribution['median']} | {distribution['max']} |"
        )
    lines.extend([
        "",
        "This sensitivity condition was added after inspecting the primary development run. It is exploratory, does not replace the primary endpoint, and must not be interpreted as confirmatory evidence.",
        "",
        "## Interpretation",
        "",
        "The null preserves each observation's character multiset, lexical-run length, whitespace, punctuation positions, and observation boundary while disrupting local order. Differences therefore describe sequence dependence relative to this specific null only.",
        "",
        "The corpus is project-authored and small. The generator receives only observation IDs and raw sentence strings; gold facts, phenomenon labels, and adjudication fields are not passed to it. These results cannot establish natural-language generalization, wordhood, semantic units, or human agreement.",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input", type=Path, default=Path("data/nca_1_5a_corpus.jsonl")
    )
    parser.add_argument(
        "--output", type=Path,
        default=Path("experiments/results/seg11_sequence_dependence_p1.json"),
    )
    parser.add_argument(
        "--report", type=Path,
        default=Path("experiments/results/seg11_sequence_dependence_p1.md"),
    )
    args = parser.parse_args()

    training, targets = load_text_splits(args.input)
    result = run_sequence_dependence_diagnostic(training, targets)
    # Explicit post-primary sensitivity: minimum two-codepoint candidates and
    # recurrence >=2. This is exploratory and cannot replace the frozen primary.
    sensitivity = run_sequence_dependence_diagnostic(
        training,
        targets,
        min_length=2,
        min_occurrences=2,
    )
    result["exploratory_threshold_sensitivity"] = sensitivity
    result["exploratory_threshold_sensitivity_label"] = (
        "POST_PRIMARY_EXPLORATORY_NOT_CONFIRMATORY"
    )
    result["source"] = {
        "dataset_id": "NCA-1.5A-PROJECT-AUTHORED",
        "evidence_class": "PROJECT_AUTHORED_DEVELOPMENT_ONLY",
        "generator_fields": ["observation_id", "raw_sentence"],
        "gold_fields_passed_to_generator": False,
        "external_corpus_downloaded": False,
        "provider_contacted": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    args.report.write_text(render_report(result), encoding="utf-8", newline="\n")
    print(json.dumps({
        "output": str(args.output),
        "report": str(args.report),
        "training_observations": len(training),
        "target_observations": len(targets),
        "candidate_count": result["observed"]["candidate_count"],
        "target_occurrence_count": result["observed"]["target_occurrence_count"],
        "null_replicates": result["null_control"]["seed_count"],
    }, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
