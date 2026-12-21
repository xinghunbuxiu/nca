"""Exact-surface robustness boundary diagnostic for SEG-11."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from experiments.run_segmentation11_composition_transfer import load_fixture
from experiments.segmentation11_sequence_dependence import run_sequence_dependence_diagnostic


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("data/seg11_internal_variation_fixture_v1.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("experiments/results/seg11_internal_variation_01.json"))
    parser.add_argument("--report", type=Path, default=Path("experiments/results/seg11_internal_variation_01.md"))
    args = parser.parse_args()
    training, targets, source = load_fixture(args.input)
    result = run_sequence_dependence_diagnostic(
        training, targets, seeds=tuple(range(32)),
        min_length=2, max_length=3,
        min_occurrences=4, min_distinct_observations=4,
        min_left_context_diversity=2, min_right_context_diversity=2,
        max_candidates=64,
    )
    observed = result["observed"]
    candidate_surfaces = [row["surface"] for row in observed["candidate_inventory"]]
    by_target = {}
    for observation_id, text in targets.items():
        spans = observed["target_outputs"][observation_id]
        by_target[observation_id] = {
            "text": text,
            "exact_candidate_occurrences": spans,
            "exact_candidate_surface_count": len({row["surface"] for row in spans}),
            "has_exact_candidate": bool(spans),
        }
    categories = {
        "context_only_change": ["rv-te-context", "rv-te-context-long"],
        "internal_insertion": ["rv-te-insert"],
        "internal_substitution": ["rv-te-substitute"],
        "internal_deletion": ["rv-te-delete"],
    }
    summary = {
        key: {
            "target_count": len(ids),
            "targets_with_exact_candidate": sum(by_target[oid]["has_exact_candidate"] for oid in ids),
            "exact_occurrence_count": sum(len(by_target[oid]["exact_candidate_occurrences"]) for oid in ids),
        }
        for key, ids in categories.items()
    }
    payload = {
        "schema": "NCA-SEG11-INTERNAL-VARIATION-BOUNDARY-01",
        "source": source,
        "configuration": result["configuration"],
        "configuration_sha256": result["configuration_sha256"],
        "null_control": result["null_control"]["scalar_distributions"],
        "candidate_inventory": observed["candidate_inventory"],
        "candidate_surfaces": candidate_surfaces,
        "targets": by_target,
        "category_summary": summary,
        "claim_boundary": "EXACT_SURFACE_MATCH_BASELINE_ONLY_NO_MORPHOLOGICAL_OR_SEMANTIC_GENERALIZATION",
        "gold_labels_used": False,
    }
    report = [
        "# SEGMENTATION-11 Internal Variation Boundary — Development Results 01",
        "",
        "**Evidence class:** project-authored controlled fixture only.",
        "**Interpretation:** tests exact-surface transfer under context changes and controlled internal edits; it does not test semantic or morphological understanding.",
        "",
        f"- Training observations: {source['training_observation_count']}",
        f"- Target observations: {source['target_observation_count']}",
        f"- Source-family overlap: {source['source_family_overlap_count']}",
        f"- Candidate surfaces: {', '.join(candidate_surfaces)}",
        "- Null controls: 32 within-observation lexical-run shuffles.",
        "",
        "## Results by perturbation",
        "",
        "| Perturbation | Targets | Targets with exact candidate | Exact occurrences |",
        "|---|---:|---:|---:|",
    ]
    labels = {
        "context_only_change": "Context changed; internal surface intact",
        "internal_insertion": "Internal insertion",
        "internal_substitution": "Internal substitution",
        "internal_deletion": "Internal deletion",
    }
    for key, row in summary.items():
        report.append(f"| {labels[key]} | {row['target_count']} | {row['targets_with_exact_candidate']} | {row['exact_occurrence_count']} |")
    report.extend([
        "",
        "## Per-target projection",
        "",
        "| Target | Text | Exact candidate surfaces |",
        "|---|---|---|",
    ])
    for oid, row in by_target.items():
        surfaces = ", ".join(span["surface"] for span in row["exact_candidate_occurrences"]) or "—"
        report.append(f"| {oid} | {row['text']} | {surfaces} |")
    report.extend([
        "",
        "## Interpretation",
        "",
        "The exact-substring proposer is expected to transfer unchanged candidate surfaces across new left/right contexts. Internal insertion, substitution, or deletion changes the surface string and therefore cannot be recognized by exact substring projection unless another independently learned candidate matches. A failure here is a measured boundary of the current mechanism, not evidence that the underlying text has no reusable structure.",
        "",
        "No edit-distance, character alignment, morpheme, semantic, or morphological inference is performed. The experiment does not justify adding fuzzy matching to the generator; any such method would require a separately specified and independently evaluated hypothesis.",
        "",
        "This authored fixture is not natural-language evidence and does not qualify P2.",
        "",
    ])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    args.report.write_text("\n".join(report), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
