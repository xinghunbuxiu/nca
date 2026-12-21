"""Predeclared synthetic stress fixture for SEGMENTATION-11 generator discrimination.

The fixture is intentionally synthetic and is not a linguistic benchmark or P2 corpus.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from experiments.segmentation11_generator_adapter import run_common_input_diagnostic

SCHEMA = "NCA-SEG11-SYNTHETIC-STRUCTURAL-STRESS-01"

# Frozen before execution: repeated multi-code-point patterns, variable contexts,
# overlapping/nested substrings, punctuation boundaries, and an unseen target.
TRAINING = {
    "stress-tr-01": "我在山海风中研究语言",
    "stress-tr-02": "他们从山海风里研究文字",
    "stress-tr-03": "山海风中断了旅程",
    "stress-tr-04": "山海风中吹来雾气",
    "stress-tr-05": "看海风中游船只",
    "stress-tr-06": "听海风中传来歌声",
    "stress-tr-07": "山海之间有回声",
    "stress-tr-08": "山海相连通向远方",
}
TARGETS = {
    "stress-te-01": "山海风中研究记录。",
    "stress-te-02": "研究者在山海风里研究方法！",
    "stress-te-03": "龘龘龘",
}
CONFIG = {
    "a_min_occurrences": 3,
    "a_min_distinct_observations": 2,
    "a_max_length": 5,
    "b_min_occurrences": 3,
    "b_min_distinct_observations": 2,
    "b_min_left_context_diversity": 2,
    "b_min_right_context_diversity": 2,
    "b_max_length": 5,
    "b_max_candidates": 64,
}


def run_synthetic_stress_diagnostic() -> dict[str, Any]:
    fixture = {
        "schema": SCHEMA,
        "training": dict(sorted(TRAINING.items())),
        "targets": dict(sorted(TARGETS.items())),
        "config": CONFIG,
    }
    fixture_bytes = json.dumps(
        fixture, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    diagnostic = run_common_input_diagnostic(
        TRAINING, TARGETS, **CONFIG
    )
    methods = {row["method_id"]: row for row in diagnostic["methods"]}
    profiles = diagnostic["comparison"]["per_target_span_diagnostics"]
    punctuation_free = all(
        not any(char.isspace() or char in "，。！？；：、,.!?;:" for char in span["surface"])
        for method in methods.values()
        for spans in method["outputs"].values()
        for span in spans
    )
    b_nested_pairs = sum(
        row["method_b_span_relations"]["nested_pairs"] for row in profiles.values()
    )
    b_crossing_pairs = sum(
        row["method_b_span_relations"]["crossing_pairs"] for row in profiles.values()
    )
    a_overlapping_pairs = sum(
        row["method_a_span_relations"]["overlapping_pairs"] for row in profiles.values()
    )
    b_multicodepoint_spans = sum(
        1 for spans in methods["B"]["outputs"].values()
        for span in spans if span["end"] - span["start"] > 1
    )
    no_proposal_both = [
        target_id for target_id, row in profiles.items()
        if row["method_a_no_proposal"] and row["method_b_no_proposal"]
    ]
    checks = {
        "same_frozen_input_manifest": diagnostic["comparison"]["same_exact_input_manifest"],
        "method_a_is_non_overlapping": a_overlapping_pairs == 0,
        "method_b_preserves_nested_hypotheses": b_nested_pairs > 0,
        "method_b_preserves_crossing_hypotheses": b_crossing_pairs > 0,
        "method_b_emits_multicodepoint_spans": b_multicodepoint_spans > 0,
        "punctuation_and_whitespace_excluded": punctuation_free,
        "explicit_both_no_proposal_target": "stress-te-03" in no_proposal_both,
        "all_targets_retained": set(profiles) == set(TARGETS),
    }
    return {
        "schema": SCHEMA,
        "fixture": {
            "sha256": hashlib.sha256(fixture_bytes).hexdigest(),
            "training_count": len(TRAINING),
            "target_count": len(TARGETS),
            "design": [
                "repeated multi-code-point patterns",
                "nested and crossing substring hypotheses",
                "left/right context diversity",
                "punctuation-attached target surfaces with punctuation excluded",
                "explicit unseen no-proposal target",
            ],
            "status": "PREDECLARED_SYNTHETIC_CONTROLLED_STRESS_FIXTURE",
        },
        "config": CONFIG,
        "diagnostic": diagnostic,
        "structural_summary": {
            "method_a_span_count": sum(len(v) for v in methods["A"]["outputs"].values()),
            "method_b_span_count": sum(len(v) for v in methods["B"]["outputs"].values()),
            "method_b_nested_pair_count": b_nested_pairs,
            "method_b_crossing_pair_count": b_crossing_pairs,
            "method_a_overlapping_pair_count": a_overlapping_pairs,
            "method_b_multicodepoint_span_count": b_multicodepoint_spans,
            "both_no_proposal_target_ids": no_proposal_both,
            "punctuation_and_whitespace_excluded": punctuation_free,
        },
        "predeclared_checks": checks,
        "all_predeclared_checks_pass": all(checks.values()),
        "study_scope": {
            "tier": "SYNTHETIC_CONTROLLED_METHOD_DISCRIMINATION_DIAGNOSTIC",
            "natural_source_material": False,
            "p2_eligible": False,
            "gold_labels_used": False,
            "human_review_performed": False,
            "linguistic_correctness_established": False,
            "method_superiority_established": False,
            "winner_selected": False,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", type=Path,
        default=Path("experiments/results/segmentation11_synthetic_structural_stress.json"),
    )
    args = parser.parse_args()
    result = run_synthetic_stress_diagnostic()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\\n",
        encoding="utf-8", newline="\\n",
    )
    print("SEG-11 synthetic structural stress diagnostic:")
    print(json.dumps({
        "fixture": result["fixture"],
        "structural_summary": result["structural_summary"],
        "predeclared_checks": result["predeclared_checks"],
        "all_predeclared_checks_pass": result["all_predeclared_checks_pass"],
        "output": args.output.as_posix(),
        "study_scope": result["study_scope"],
    }, ensure_ascii=False, sort_keys=True))
    if not result["all_predeclared_checks_pass"]:
        raise SystemExit("predeclared synthetic stress checks failed")


if __name__ == "__main__":
    main()
