"""Evaluate the no-model P01 written-symbol association baseline.

This is a narrow supervised recall test. Teacher-labelled examples are passed
to fit; held-out labels are used only by the evaluator. No audio is present,
so pronunciation and auditory discrimination are out of scope.
"""
from __future__ import annotations

import json
from pathlib import Path

from nca.token_association_learning import (
    LabeledToken, TokenAssociationLearner, evaluate,
)


def run() -> dict:
    training = tuple(
        LabeledToken(f"train-{token}-{index}", token, label)
        for token, label in (
            ("a", "single_final"), ("o", "single_final"),
            ("e", "single_final"), ("b", "not_single_final"),
            ("m", "not_single_final"), ("d", "not_single_final"),
        )
        for index in (1, 2)
    )
    heldout = tuple(
        LabeledToken(f"heldout-{token}-record-{index}", token, label)
        for token, label in (
            ("a", "single_final"), ("o", "single_final"),
            ("e", "single_final"), ("b", "not_single_final"),
            ("m", "not_single_final"), ("d", "not_single_final"),
            ("ü", "out_of_scope_for_p01"),
        )
        for index in (1, 2)
    )
    train_ids = {row.evidence_id for row in training}
    heldout_ids = {row.evidence_id for row in heldout}
    if train_ids & heldout_ids:
        raise RuntimeError("training/held-out evidence ID leakage")

    learner = TokenAssociationLearner(min_support=2, min_purity=1.0)
    associations = learner.fit(training)
    report = evaluate(
        learner, heldout, abstention_labels={"out_of_scope_for_p01"}
    )
    assertions = {
        "six_seen_tokens_learned": len(associations) == 6,
        "seen_tokens_recalled_in_heldout": (
            report["correct_predictions"] == 12
            and sum(
                item["correct"] and not item["correct_abstention"]
                for item in report["results"]
            ) == 12
        ),
        "seen_token_selective_accuracy_is_100_percent": report["selective_accuracy"] == 1.0,
        "heldout_coverage_is_12_of_14": report["covered"] == 12 and report["total"] == 14,
        "out_of_scope_token_is_not_mislabeled_as_negative": (
            heldout[-2].label == "out_of_scope_for_p01"
            and heldout[-1].label == "out_of_scope_for_p01"
        ),
        "heldout_unknown_tokens_rejected": (
            report["results"][-2]["status"] == "UNKNOWN"
            and report["results"][-1]["status"] == "UNKNOWN"
        ),
        "training_and_heldout_ids_disjoint": not bool(train_ids & heldout_ids),
        "overall_accuracy_includes_correct_abstentions": (
            report["correct"] == 14
            and report["correct_abstentions"] == 2
            and report["accuracy"] == 1.0
        ),
    }
    passed = (
        len(training) == 12
        and len(heldout) == 14
        and all(assertions.values())
        and report["selective_accuracy"] == 1.0
    )
    return {
        "experiment": "ZH-PY-P01-TOKEN-ASSOCIATION-BASELINE",
        "mode": "NO_FOUNDATION_MODEL",
        "training_examples": len(training),
        "heldout_examples": len(heldout),
        "training_evidence_ids_disjoint_from_heldout": not bool(train_ids & heldout_ids),
        "learned_associations": [
            {
                "token": item.token,
                "label": item.label,
                "support": item.support,
                "alternatives": list(item.alternatives),
            }
            for item in associations
        ],
        "heldout": report,
        "heldout_scope_note": "New evidence IDs only; the learner receives exact token strings, not sentence context.",
        "assertions": assertions,
        "interpretation_boundary": {
            "proven": [
                "teacher-labelled exact-token/category associations can be stored",
                "the learner can recall seen tokens on held-out evidence records",
                "unknown tokens are rejected rather than force-classified",
            ],
            "not_proven": [
                "independent discovery of pinyin rules",
                "understanding of vowel articulation or phonetic values",
                "pronunciation or auditory discrimination",
                "recognition from arbitrary sentence text or handwriting",
                "general Chinese comprehension",
            ],
        },
    } | {"passed": passed}


def main() -> None:
    result = run()
    output = Path("experiments/results/zh_pinyin_p01_association_baseline.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    if not result["passed"]:
        raise SystemExit("P01 association baseline failed")


if __name__ == "__main__":
    main()
