"""Run edit-alignment hypotheses over the frozen internal-variation fixture."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from experiments.run_segmentation11_composition_transfer import load_fixture
from experiments.segmentation11_sequence_dependence import run_sequence_dependence_diagnostic
from experiments.segmentation11_edit_alignment_hypotheses import enumerate_edit_hypotheses
from experiments.segmentation11_alignment_span_audit import audit_expected_spans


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

    # Evaluation-only authored spans; never passed to candidate generation.
    expected_spans = {
        "rv-te-context": (1, 3),
        "rv-te-context-long": (2, 5),
        "rv-te-insert": (0, 4),
        "rv-te-substitute": (0, 3),
        "rv-te-delete": (0, 2),
    }
    span_audit = audit_expected_spans(result, expected_spans)
    result["evaluation_only_span_audit"] = span_audit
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
        "| Target | Text | Candidate | Span | Matched | Candidate cov. | Target cov. | Similarity | Rank | Alignments | C-left | C-right | T-left | T-right |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for oid, row in result["targets"].items():
        if not row["hypotheses"]:
            lines.append(f"| {oid} | {row['text']} | — | — | — | — | — | — | — | — | — | — | — | — |")
        for h in row["hypotheses"]:
            lines.append(
                f"| {oid} | {row['text']} | {h['candidate']} | "
                f"[{h['start']}, {h['end']}) = {h['target_surface']} | "
                f"{h['lcs_length']} | {h['candidate_coverage']:.3f} | "
                f"{h['target_coverage']:.3f} | {h['normalized_lcs_similarity']:.3f} | "
                f"{h['inspection_rank']} | {h['optimal_alignment_count']} | "
                f"{h['candidate_left_boundary_match_rate']:.3f} | "
                f"{h['candidate_right_boundary_match_rate']:.3f} | "
                f"{h['target_left_boundary_match_rate']:.3f} | "
                f"{h['target_right_boundary_match_rate']:.3f} |"
            )
    lines.extend([
        "",
        "## Evaluation-only span recovery and boundary noise",
        "",
        f"- Expected target spans recovered: {span_audit['target_count'] - span_audit['targets_missing_expected_span']}/{span_audit['target_count']}",
        f"- Hypotheses on expected spans: {span_audit['expected_span_hypothesis_count']}",
        f"- Off-target span hypotheses: {span_audit['off_target_hypothesis_count']}",
        f"- Expected spans ranked first: {span_audit['targets_expected_span_top_rank']}/{span_audit['target_count']}",
        "",
        "| Target | Expected span | Best inspection rank | Top-rank ties | On-span hypotheses | Off-target hypotheses |",
        "|---|---|---:|---:|---:|---:|",
    ])
    for oid, row in span_audit["per_target"].items():
        expected = row["expected_span"]
        lines.append(
            f"| {oid} | [{expected['start']}, {expected['end']}) = {expected['surface']} | "
            f"{row['best_inspection_rank']} | {row['top_rank_tie_count']} | "
            f"{row['expected_span_hypothesis_count']} | {row['off_target_hypothesis_count']} |"
        )
    lines.extend([
        "",
        "Expected spans are evaluator-only metadata. They are not passed to the candidate proposer or alignment enumerator.",
        "",
        "## Interpretation and limits",
        "",
        "The enumerator uses longest-common-subsequence alignments to expose possible correspondences after insertion, deletion, or substitution. It orders inspection by normalized LCS similarity (2 * LCS / (candidate length + target-span length)); tied scores share a dense rank. This ordering is non-destructive: all hypotheses remain in the output and no best match is selected. Each hypothesis also reports four independent endpoint-match rates across all optimal alignments (candidate-left, candidate-right, target-left, target-right). These are deliberately not collapsed into a composite score. Shared subsequences can create false correspondences, particularly for short strings. Coverage thresholds are fixed development parameters, not learned semantic criteria.",
        "",
        "This output is not integrated into the candidate generator and does not establish morphology, semantic identity, wordhood, or natural-language validity. Authored fixture only; P2 remains blocked.",
        "",
    ])
    args.report.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({
        "candidate_surfaces": candidates,
        "target_hypothesis_counts": {oid: row["hypothesis_count"] for oid, row in result["targets"].items()},
        "total_hypotheses": sum(row["hypothesis_count"] for row in result["targets"].values()),
        "expected_spans_top_rank": span_audit["targets_expected_span_top_rank"],
        "off_target_hypothesis_count": span_audit["off_target_hypothesis_count"],
    }, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
