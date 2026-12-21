"""Variable-length and overlapping-hypothesis SEG-11 development run."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from experiments.run_segmentation11_composition_transfer import load_fixture
from experiments.segmentation11_sequence_dependence import run_sequence_dependence_diagnostic


def render_report(result: dict) -> str:
    observed = result["observed"]
    null = result["null_control"]["scalar_distributions"]
    lines = [
        "# SEGMENTATION-11 Variable-Length and Overlap — Development Run 01",
        "",
        "**Evidence class:** project-authored controlled fixture only.",
        "**Claim boundary:** not natural-language validation, wordhood, semantic understanding, or accuracy.",
        "",
        f"- Fixture SHA-256: `{result['source']['raw_file_sha256']}`",
        f"- Training observations: {result['source']['training_observation_count']}",
        f"- Target observations: {result['source']['target_observation_count']}",
        f"- Train/target source-family overlap: {result['source']['source_family_overlap_count']}",
        f"- Null replicates: {result['null_control']['seed_count']}",
        "",
        "## Observed candidate inventory",
        "",
        "| Surface | Codepoint length | Training occurrences | Distinct observations | Left contexts | Right contexts |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in observed["candidate_inventory"]:
        lines.append(
            f"| {row['surface']} | {row['codepoint_length']} | "
            f"{row['training_occurrence_count']} | "
            f"{row['distinct_training_observation_count']} | "
            f"{row['left_context_diversity']} | {row['right_context_diversity']} |"
        )
    lines.extend([
        "",
        "## Projection and overlap",
        "",
        f"- Candidate count: {observed['candidate_count']}",
        f"- Candidate length distribution: `{json.dumps(observed['candidate_lengths'], ensure_ascii=False, sort_keys=True)}`",
        f"- Target candidate occurrences: {observed['target_occurrence_count']}",
        f"- Adjacent target candidate pairs: {observed['target_adjacent_candidate_pair_count']}",
        f"- Unseen adjacent target pairs: {observed['target_unseen_adjacent_candidate_pair_count']}",
        f"- Targets with no proposal: {observed['no_proposal_target_count']}",
        "",
        "| Target | Surface | Start | End |",
        "|---|---|---:|---:|",
    ])
    for oid, spans in observed["target_outputs"].items():
        for span in spans:
            lines.append(f"| {oid} | {span['surface']} | {span['start']} | {span['end']} |")
    lines.extend([
        "",
        "## Null comparison",
        "",
        "| Measure | Observed | Null min | Null median | Null max |",
        "|---|---:|---:|---:|---:|",
    ])
    for field, label in (
        ("candidate_count", "Candidates"),
        ("multi_codepoint_candidate_count", "Multi-codepoint candidates"),
        ("target_candidate_surface_count", "Target candidate surfaces"),
        ("target_occurrence_count", "Target occurrences"),
        ("target_adjacent_candidate_pair_count", "Adjacent pairs"),
        ("target_unseen_adjacent_candidate_pair_count", "Unseen adjacent pairs"),
        ("no_proposal_target_count", "Targets with no proposal"),
    ):
        d = null[field]
        lines.append(f"| {label} | {observed[field]} | {d['min']} | {d['median']} | {d['max']} |")
    lines.extend([
        "",
        "## Interpretation and limits",
        "",
        "This experiment tests whether the existing raw-substring proposer can retain candidates of different lengths and preserve overlapping target projections. It does not select a single segmentation path. The fixture is authored and deliberately controlled; null ranges are descriptive only and are not a formal significance test.",
        "",
        "No claim about natural-language correctness, wordhood, semantic understanding, or P2 eligibility is made.",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("data/seg11_variable_length_overlap_fixture_v1.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("experiments/results/seg11_variable_length_overlap_01.json"))
    parser.add_argument("--report", type=Path, default=Path("experiments/results/seg11_variable_length_overlap_01.md"))
    args = parser.parse_args()
    training, targets, source = load_fixture(args.input)
    result = run_sequence_dependence_diagnostic(
        training, targets, seeds=tuple(range(32)),
        min_length=2, max_length=3,
        min_occurrences=4, min_distinct_observations=4,
        min_left_context_diversity=2, min_right_context_diversity=2,
        max_candidates=64,
    )
    result["source"] = source
    result["experiment_label"] = "VARIABLE_LENGTH_OVERLAP_DEVELOPMENT_01"
    result["claim_boundary"] = "AUTHORED_FIXTURE_ONLY_OVERLAPPING_SURFACE_HYPOTHESES"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    args.report.write_text(render_report(result), encoding="utf-8")
    print(json.dumps({
        "candidate_count": result["observed"]["candidate_count"],
        "candidate_lengths": result["observed"]["candidate_lengths"],
        "target_occurrence_count": result["observed"]["target_occurrence_count"],
        "target_adjacent_candidate_pair_count": result["observed"]["target_adjacent_candidate_pair_count"],
        "null_replicates": result["null_control"]["seed_count"],
    }, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
