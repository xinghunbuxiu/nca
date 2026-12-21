"""Run edit-alignment hypotheses over the frozen internal-variation fixture."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from experiments.run_segmentation11_composition_transfer import load_fixture
from experiments.segmentation11_sequence_dependence import run_sequence_dependence_diagnostic
from experiments.segmentation11_edit_alignment_hypotheses import enumerate_edit_hypotheses


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("data/seg11_internal_variation_fixture_v1.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("experiments/results/seg11_edit_alignment_hypotheses_01.json"))
    parser.add_argument("--report", type=Path, default=Path("experiments/results/seg11_edit_alignment_hypotheses_01.md"))
    args = parser.parse_args()
    training, targets, source = load_fixture(args.input)
    baseline = run_sequence_dependence_diagnostic(
        training, targets, seeds=tuple(range(32)),
        min_length=2, max_length=3,
        min_occurrences=4, min_distinct_observations=4,
        min_left_context_diversity=2, min_right_context_diversity=2,
        max_candidates=64,
    )
    candidates = [row["surface"] for row in baseline["observed"]["candidate_inventory"]]
    result = enumerate_edit_hypotheses(candidates, targets)
    result["source"] = source
    result["baseline_candidate_configuration_sha256"] = baseline["configuration_sha256"]
    result["baseline_candidate_surfaces"] = candidates
    result["generator_modified"] = False
    result["gold_labels_used"] = False
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# SEGMENTATION-11 Edit-Alignment Hypotheses — Development Run 01",
        "",
        "**Evidence class:** project-authored controlled fixture only.",
        "**Role:** separate analysis probe; candidate generator is unchanged.",
        "**Selection:** none. Every qualifying candidate/span/alignment hypothesis is retained.",
        "",
        f"- Baseline candidates: {', '.join(candidates)}",
        f"- Source-family overlap: {source['source_family_overlap_count']}",
        f"- Thresholds: candidate coverage >= {result['configuration']['min_candidate_coverage']:.3f}; target coverage >= {result['configuration']['min_target_coverage']:.3f}; length delta <= {result['configuration']['max_length_delta']}",
        "",
        "## Hypotheses by target",
        "",
        "| Target | Text | Candidate | Span | Matched code points | Candidate coverage | Target coverage | Optimal alignments |",
        "|---|---|---|---|---:|---:|---:|---:|",
    ]
    for oid, row in result["targets"].items():
        if not row["hypotheses"]:
            lines.append(f"| {oid} | {row['text']} | — | — | — | — | — | — |")
        for h in row["hypotheses"]:
            lines.append(
                f"| {oid} | {row['text']} | {h['candidate']} | "
                f"[{h['start']}, {h['end']}) = {h['target_surface']} | "
                f"{h['lcs_length']} | {h['candidate_coverage']:.3f} | "
                f"{h['target_coverage']:.3f} | {h['optimal_alignment_count']} |"
            )
    lines.extend([
        "",
        "## Interpretation and limits",
        "",
        "The enumerator uses longest-common-subsequence alignments to expose possible correspondences after insertion, deletion, or substitution. It deliberately keeps competing candidates and spans; it does not decide which alignment is linguistically correct. Shared subsequences can create false correspondences, particularly for short strings. Coverage thresholds are fixed development parameters, not learned semantic criteria.",
        "",
        "This output is not integrated into the candidate generator and does not establish morphology, semantic identity, wordhood, or natural-language validity. Authored fixture only; P2 remains blocked.",
        "",
    ])
    args.report.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({
        "candidate_surfaces": candidates,
        "target_hypothesis_counts": {oid: row["hypothesis_count"] for oid, row in result["targets"].items()},
        "total_hypotheses": sum(row["hypothesis_count"] for row in result["targets"].values()),
    }, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
