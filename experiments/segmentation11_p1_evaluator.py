#!/usr/bin/env python3
"""Independent evaluator for SEG-11 P1 exact source-alignment submissions.

Synthetic-fixture pilot only. Candidate assertions are never used as ground truth.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

SCHEMA = "NCA-SEG11-P1-SUBMISSION-01"
COORD = "UNICODE_CODE_POINT_ZERO_BASED_HALF_OPEN"
EVALUATOR = "NCA-SEG11-P1-EVALUATOR-01"
TOP_KEYS = {"schema_version", "submission_id", "responses"}
RESPONSE_KEYS = {"task_id", "source_sha256", "coordinate_system", "occurrence_class", "offsets", "spans"}
SPAN_KEYS = {"start", "end", "text"}
CLASSES = {"unique", "repeated", "absent"}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_digest(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(raw)


def occurrences(source: str, excerpt: str) -> list[int]:
    found: list[int] = []
    cursor = 0
    while True:
        at = source.find(excerpt, cursor)
        if at < 0:
            return found
        found.append(at)
        cursor = at + 1  # overlapping occurrences are intentionally included


def _exact_keys(value: dict, expected: set[str], where: str) -> None:
    if set(value) != expected:
        missing, extra = sorted(expected - set(value)), sorted(set(value) - expected)
        raise ValueError(f"{where}: missing={missing}, extra={extra}")


def load_manifest(payload: dict) -> dict[str, dict]:
    if not isinstance(payload, dict) or payload.get("evidence_class") != "SYNTHETIC_FIXTURE":
        raise ValueError("manifest must be explicitly classified SYNTHETIC_FIXTURE")
    items = payload.get("items")
    if not isinstance(items, list):
        raise ValueError("manifest items must be an array")
    tasks: dict[str, dict] = {}
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise ValueError(f"manifest item {index} must be an object")
        task_id = item.get("item_id")
        if not isinstance(task_id, str) or not task_id:
            raise ValueError(f"manifest item {index} has invalid item_id")
        if task_id in tasks:
            raise ValueError(f"duplicate manifest task_id: {task_id}")
        source, excerpt = item.get("source_text"), item.get("excerpt_text")
        if not isinstance(source, str) or not isinstance(excerpt, str) or not excerpt:
            raise ValueError(f"manifest task {task_id} has invalid source/excerpt")
        actual_digest = sha256(source.encode("utf-8", errors="strict"))
        if item.get("raw_source_sha256") != actual_digest:
            raise ValueError(f"manifest source digest mismatch: {task_id}")
        if item.get("coordinate_system") != COORD:
            raise ValueError(f"manifest coordinate system mismatch: {task_id}")
        tasks[task_id] = item
    return tasks


def _validate_envelope(submission: Any) -> tuple[str, list]:
    if not isinstance(submission, dict):
        raise ValueError("submission envelope must be an object")
    _exact_keys(submission, TOP_KEYS, "submission")
    if submission["schema_version"] != SCHEMA:
        raise ValueError("unsupported submission schema_version")
    sid = submission["submission_id"]
    if not isinstance(sid, str) or not sid.strip():
        raise ValueError("submission_id must be a non-empty string")
    if not isinstance(submission["responses"], list):
        raise ValueError("responses must be an array")
    return sid, submission["responses"]


def evaluate(manifest_payload: dict, submission: Any) -> dict:
    tasks = load_manifest(manifest_payload)
    submission_id, responses = _validate_envelope(submission)
    manifest_digest = canonical_digest(manifest_payload)
    submission_digest = canonical_digest(submission)

    grouped: dict[str, list] = {}
    unknown = []
    malformed = []
    for index, response in enumerate(responses):
        if not isinstance(response, dict):
            malformed.append({"response_index": index, "reason": "response_not_object"})
            continue
        task_id = response.get("task_id")
        if not isinstance(task_id, str) or not task_id:
            malformed.append({"response_index": index, "reason": "invalid_task_id"})
            continue
        if task_id not in tasks:
            unknown.append({"response_index": index, "task_id": task_id, "outcome": "UNKNOWN_TASK_ID"})
            continue
        grouped.setdefault(task_id, []).append(response)

    outcomes = []
    for task_id, task in tasks.items():
        candidates = grouped.get(task_id, [])
        if not candidates:
            outcomes.append({"task_id": task_id, "outcome": "MISSING_RESPONSE"})
            continue
        if len(candidates) > 1:
            outcomes.append({"task_id": task_id, "outcome": "DUPLICATE_RESPONSE", "response_count": len(candidates)})
            continue
        response = candidates[0]
        try:
            _exact_keys(response, RESPONSE_KEYS, f"response {task_id}")
            if not isinstance(response["source_sha256"], str) or len(response["source_sha256"]) != 64:
                raise TypeError("source_sha256 must be a 64-character string")
            if response["source_sha256"] != task["raw_source_sha256"]:
                outcome = "SOURCE_DIGEST_MISMATCH"
            elif response["coordinate_system"] != COORD:
                outcome = "COORDINATE_SYSTEM_MISMATCH"
            elif response["occurrence_class"] not in CLASSES:
                raise TypeError("invalid occurrence_class")
            else:
                offsets = response["offsets"]
                spans = response["spans"]
                if not isinstance(offsets, list) or any(type(x) is not int or x < 0 for x in offsets):
                    raise TypeError("offsets must be non-negative integer array")
                if not isinstance(spans, list) or any(not isinstance(x, dict) for x in spans):
                    raise TypeError("spans must be an object array")
                source, excerpt = task["source_text"], task["excerpt_text"]
                expected_offsets = occurrences(source, excerpt)
                expected_class = "absent" if not expected_offsets else ("unique" if len(expected_offsets) == 1 else "repeated")
                if response["occurrence_class"] != expected_class:
                    outcome = "WRONG_OCCURRENCE_CLASS"
                elif offsets != expected_offsets:
                    outcome = "WRONG_OFFSETS"
                else:
                    valid_spans = True
                    if len(spans) != len(offsets):
                        valid_spans = False
                    else:
                        for span, start in zip(spans, offsets):
                            try:
                                _exact_keys(span, SPAN_KEYS, "span")
                                end = span["end"]
                                if type(span["start"]) is not int or type(end) is not int:
                                    valid_spans = False
                                    break
                                if span["start"] != start or end != start + len(excerpt) or span["text"] != excerpt:
                                    valid_spans = False
                                    break
                                if source[start:end] != excerpt:
                                    valid_spans = False
                                    break
                            except (ValueError, TypeError, KeyError):
                                valid_spans = False
                                break
                    outcome = "EXACT_MATCH" if valid_spans else "WRONG_SPANS"
        except (ValueError, TypeError, KeyError):
            outcome = "MALFORMED_RESPONSE"
        outcomes.append({"task_id": task_id, "outcome": outcome})

    counts = Counter(row["outcome"] for row in outcomes)
    counts.update(row["outcome"] for row in unknown)
    counts["MALFORMED_RESPONSE"] += len(malformed)
    return {
        "evaluator_version": EVALUATOR,
        "evidence_class": "SYNTHETIC_FIXTURE",
        "claim_scope": "exact source alignment on the supplied synthetic manifest only",
        "submission_id": submission_id,
        "manifest_sha256": manifest_digest,
        "submission_sha256": submission_digest,
        "task_outcomes": outcomes,
        "unknown_responses": unknown,
        "malformed_unassigned_responses": malformed,
        "outcome_counts": dict(sorted(counts.items())),
        "qualification_status": "NOT_ASSIGNED",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--submission", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    submission = json.loads(args.submission.read_text(encoding="utf-8"))
    report = evaluate(manifest, submission)
    # Exclusive creation prevents silently replacing a prior report.
    with args.report.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, sort_keys=True, indent=2)
        handle.write("\n")
    print(json.dumps({"submission_id": report["submission_id"], "outcome_counts": report["outcome_counts"], "report": str(args.report)}, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
