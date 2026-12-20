#!/usr/bin/env python3
"""Descriptive baseline for the provisional Chinese task-understanding set.

This intentionally scores only the existing coarse intent classifier. It does
not claim task-type, slot, reference, constraint, or clarification competence.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nca.intent import classify_intent

DATASET = Path(__file__).with_name("chinese_task_understanding_v1.draft.json")


def evaluate(dataset_path: Path = DATASET) -> dict:
    payload = json.loads(dataset_path.read_text(encoding="utf-8"))
    samples = payload["samples"]
    matrix: Counter[tuple[str, str]] = Counter()
    errors = []
    raw_classifier_labels: Counter[str] = Counter()

    for sample in samples:
        expected = sample["reference"]["speech_act"]
        result = classify_intent(sample["prompt"])
        raw_classifier_labels[result.status] += 1
        predicted = "QUESTION" if result.status == "QUESTION" else "NON_QUESTION"
        gold = "QUESTION" if expected == "QUESTION" else "NON_QUESTION"
        matrix[(gold, predicted)] += 1
        if gold != predicted:
            errors.append({
                "id": sample["id"],
                "prompt": sample["prompt"],
                "gold_binary": gold,
                "predicted_binary": predicted,
                "raw_classifier_status": result.status,
                "reason": result.reason,
            })

    total = len(samples)
    correct = matrix[("QUESTION", "QUESTION")] + matrix[("NON_QUESTION", "NON_QUESTION")]

    def grouped_metrics(key: str) -> dict:
        groups: dict[str, Counter] = {}
        for sample in samples:
            group = str(sample["reference"].get(key, ""))
            groups.setdefault(group, Counter())
            expected = sample["reference"]["speech_act"]
            result = classify_intent(sample["prompt"])
            predicted = "QUESTION" if result.status == "QUESTION" else "NON_QUESTION"
            gold = "QUESTION" if expected == "QUESTION" else "NON_QUESTION"
            groups[group][(gold, predicted)] += 1
        output = {}
        for group, counts in sorted(groups.items()):
            n = sum(counts.values())
            group_correct = counts[("QUESTION", "QUESTION")] + counts[("NON_QUESTION", "NON_QUESTION")]
            output[group] = {
                "sample_count": n,
                "accuracy": group_correct / n if n else 0.0,
                "gold_question_predicted_question": counts[("QUESTION", "QUESTION")],
                "gold_question_predicted_non_question": counts[("QUESTION", "NON_QUESTION")],
                "gold_non_question_predicted_question": counts[("NON_QUESTION", "QUESTION")],
                "gold_non_question_predicted_non_question": counts[("NON_QUESTION", "NON_QUESTION")],
            }
        return output

    return {
        "schema": "NCA-CHINESE-TASK-UNDERSTANDING-BASELINE-RESULT-02",
        "dataset_schema": payload["schema"],
        "dataset_version": payload["version"],
        "dataset_freeze_status": payload["freeze_status"],
        "sample_count": total,
        "binary_speech_act_accuracy": correct / total if total else 0.0,
        "confusion_matrix": {
            "gold_question_predicted_question": matrix[("QUESTION", "QUESTION")],
            "gold_question_predicted_non_question": matrix[("QUESTION", "NON_QUESTION")],
            "gold_non_question_predicted_question": matrix[("NON_QUESTION", "QUESTION")],
            "gold_non_question_predicted_non_question": matrix[("NON_QUESTION", "NON_QUESTION")],
        },
        "by_task_type": grouped_metrics("task_type"),
        "by_domain": grouped_metrics("domain"),
        "raw_classifier_label_counts": dict(sorted(raw_classifier_labels.items())),
        "errors": errors,
        "scope": {
            "scored": ["binary QUESTION vs NON_QUESTION only", "error slices by task_type and domain"],
            "not_scored": [
                "task_type", "target", "operation", "constraints", "referents",
                "missing_information", "understanding_status", "clarification_quality",
            ],
            "general_understanding_claim_permitted": False,
            "reason": "The existing intent classifier emits coarse labels only; grouped metrics are diagnostic slices, not task-type predictions.",
        },
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(), ensure_ascii=False, indent=2))
