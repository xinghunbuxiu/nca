#!/usr/bin/env python3
"""Evaluate P1 submissions against a candidate package and evaluator-only key.

The package digest binds the exact task payload; it is not a signature and does
not establish who created or authorized either artifact.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any
from segmentation11_p1_package import (
    PACKAGE_SCHEMA, KEY_SCHEMA, COORD, digest, source_digest,
    occurrences,
)
from segmentation11_p1_evaluator import evaluate

SUBMISSION_SCHEMA = "NCA-SEG11-P1-SUBMISSION-02"


def _keys(obj: dict, expected: set[str], label: str) -> None:
    if not isinstance(obj, dict) or set(obj) != expected:
        raise ValueError(f"{label} has missing or extra fields")


def validate_package_and_key(package: Any, key: Any) -> dict:
    _keys(package, {"schema_version", "evidence_class", "claim_scope", "digest_profile", "tasks", "package_sha256"}, "package")
    if package["schema_version"] != PACKAGE_SCHEMA or package["evidence_class"] != "SYNTHETIC_FIXTURE":
        raise ValueError("unsupported or non-synthetic candidate package")
    core = {k: v for k, v in package.items() if k != "package_sha256"}
    expected_package_digest = digest(core)
    if package["package_sha256"] != expected_package_digest:
        raise ValueError("candidate package digest mismatch")
    _keys(key, {"schema_version", "evidence_class", "digest_profile", "task_package_sha256", "records"}, "answer key")
    if key["schema_version"] != KEY_SCHEMA or key["evidence_class"] != "SYNTHETIC_FIXTURE":
        raise ValueError("unsupported or non-synthetic answer key")
    if key["task_package_sha256"] != expected_package_digest or key["digest_profile"] != package["digest_profile"]:
        raise ValueError("answer key is not bound to this exact candidate package")
    if not isinstance(package["tasks"], list) or not isinstance(key["records"], list):
        raise ValueError("tasks and answer-key records must be arrays")
    if len(package["tasks"]) != len(key["records"]):
        raise ValueError("task and answer-key record counts differ")

    manifest_items, seen = [], set()
    for task, record in zip(package["tasks"], key["records"]):
        _keys(task, {"task_id", "language", "source_text", "source_sha256", "excerpt_text", "excerpt_sha256", "coordinate_system", "context_policy"}, "candidate task")
        _keys(record, {"task_id", "source_sha256", "occurrence_class", "offsets"}, "answer-key record")
        task_id = task["task_id"]
        if not isinstance(task_id, str) or not task_id or task_id in seen or record["task_id"] != task_id:
            raise ValueError("task order/identity mismatch or duplicate task ID")
        seen.add(task_id)
        source, excerpt = task["source_text"], task["excerpt_text"]
        if not isinstance(source, str) or not isinstance(excerpt, str) or not excerpt:
            raise ValueError(f"invalid task text: {task_id}")
        actual_source_digest = source_digest(source)
        actual_excerpt_digest = source_digest(excerpt)
        if task["source_sha256"] != actual_source_digest or task["excerpt_sha256"] != actual_excerpt_digest:
            raise ValueError(f"task text digest mismatch: {task_id}")
        if task["coordinate_system"] != COORD or task["context_policy"] != "FULL_SOURCE":
            raise ValueError(f"unsupported task contract: {task_id}")
        expected_offsets = occurrences(source, excerpt)
        expected_class = "absent" if not expected_offsets else "unique" if len(expected_offsets) == 1 else "repeated"
        if record["source_sha256"] != actual_source_digest or record["offsets"] != expected_offsets or record["occurrence_class"] != expected_class:
            raise ValueError(f"sealed answer key disagrees with independently recomputed task: {task_id}")
        manifest_items.append({
            "item_id": task_id,
            "source_text": source,
            "excerpt_text": excerpt,
            "raw_source_sha256": actual_source_digest,
            "coordinate_system": COORD,
        })
    return {
        "schema_version": "NCA-SEG11-P1-EVALUATION-MANIFEST-01",
        "evidence_class": "SYNTHETIC_FIXTURE",
        "items": manifest_items,
    }


def evaluate_package(package: Any, key: Any, submission: Any) -> dict:
    manifest = validate_package_and_key(package, key)
    _keys(submission, {"schema_version", "submission_id", "task_package_sha256", "responses"}, "submission")
    if submission["schema_version"] != SUBMISSION_SCHEMA:
        raise ValueError("unsupported submission schema_version")
    if submission["task_package_sha256"] != package["package_sha256"]:
        raise ValueError("submission references a different task package")
    legacy_submission = {
        "schema_version": "NCA-SEG11-P1-SUBMISSION-01",
        "submission_id": submission["submission_id"],
        "responses": submission["responses"],
    }
    report = evaluate(manifest, legacy_submission)
    report["task_package_sha256"] = package["package_sha256"]
    report["submission_schema"] = SUBMISSION_SCHEMA
    report["qualification_status"] = "NOT_ASSIGNED"
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", required=True, type=Path)
    parser.add_argument("--answer-key", required=True, type=Path)
    parser.add_argument("--submission", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    package = json.loads(args.package.read_text(encoding="utf-8"))
    key = json.loads(args.answer_key.read_text(encoding="utf-8"))
    submission = json.loads(args.submission.read_text(encoding="utf-8"))
    report = evaluate_package(package, key, submission)
    with args.report.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, sort_keys=True, indent=2)
        handle.write("\n")
    print(json.dumps({
        "submission_id": report["submission_id"],
        "task_package_sha256": report["task_package_sha256"],
        "outcome_counts": report["outcome_counts"],
        "report": str(args.report),
    }, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
