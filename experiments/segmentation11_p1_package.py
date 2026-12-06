#!/usr/bin/env python3
"""Create a candidate-visible P1 task package and a separate evaluator-only answer key.

The package digest is an integrity binding, not a signature or trust anchor.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

PACKAGE_SCHEMA = "NCA-SEG11-P1-CANDIDATE-PACKAGE-01"
KEY_SCHEMA = "NCA-SEG11-P1-SEALED-ANSWER-KEY-01"
COORD = "UNICODE_CODE_POINT_ZERO_BASED_HALF_OPEN"


def canonical_bytes(value: Any) -> bytes:
    # Explicit local profile; this is NOT the provisional SEG-11 JCS profile.
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def source_digest(source: str) -> str:
    return hashlib.sha256(source.encode("utf-8", errors="strict")).hexdigest()


def occurrences(source: str, excerpt: str) -> list[int]:
    offsets, cursor = [], 0
    while True:
        pos = source.find(excerpt, cursor)
        if pos < 0:
            return offsets
        offsets.append(pos)
        cursor = pos + 1


def build(manifest: dict) -> tuple[dict, dict]:
    if not isinstance(manifest, dict) or manifest.get("evidence_class") != "SYNTHETIC_FIXTURE":
        raise ValueError("only SYNTHETIC_FIXTURE manifests are accepted")
    items = manifest.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("manifest items must be a non-empty array")
    public_tasks, key_records, seen = [], [], set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("manifest item must be an object")
        task_id = item.get("item_id")
        source, excerpt = item.get("source_text"), item.get("excerpt_text")
        if not isinstance(task_id, str) or not task_id or task_id in seen:
            raise ValueError("task IDs must be unique non-empty strings")
        seen.add(task_id)
        if not isinstance(source, str) or not isinstance(excerpt, str) or not excerpt:
            raise ValueError(f"invalid source or excerpt for {task_id}")
        actual_source_digest = source_digest(source)
        if item.get("raw_source_sha256") != actual_source_digest:
            raise ValueError(f"source digest mismatch for {task_id}")
        if item.get("coordinate_system") != COORD:
            raise ValueError(f"unsupported coordinate system for {task_id}")
        offsets = occurrences(source, excerpt)
        occurrence_class = "absent" if not offsets else "unique" if len(offsets) == 1 else "repeated"
        # Refuse a fixture whose authored answer fields disagree with recomputation.
        if item.get("expected_codepoint_offsets") != offsets or item.get("occurrence_class") != occurrence_class:
            raise ValueError(f"fixture answer mismatch for {task_id}")
        public_tasks.append({
            "task_id": task_id,
            "language": item.get("language"),
            "source_text": source,
            "source_sha256": actual_source_digest,
            "excerpt_text": excerpt,
            "excerpt_sha256": hashlib.sha256(excerpt.encode("utf-8")).hexdigest(),
            "coordinate_system": COORD,
            "context_policy": "FULL_SOURCE",
        })
        key_records.append({
            "task_id": task_id,
            "source_sha256": actual_source_digest,
            "occurrence_class": occurrence_class,
            "offsets": offsets,
        })
    package_core = {
        "schema_version": PACKAGE_SCHEMA,
        "evidence_class": "SYNTHETIC_FIXTURE",
        "claim_scope": "candidate-visible exact source alignment task data only",
        "digest_profile": "NCA-SEG11-P1-CANONICAL-JSON-SHA256-01",
        "tasks": public_tasks,
    }
    package_sha = digest(package_core)
    package = dict(package_core)
    package["package_sha256"] = package_sha
    answer_key = {
        "schema_version": KEY_SCHEMA,
        "evidence_class": "SYNTHETIC_FIXTURE",
        "digest_profile": package_core["digest_profile"],
        "task_package_sha256": package_sha,
        "records": key_records,
    }
    return package, answer_key


def write_exclusive(path: Path, value: dict) -> None:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(payload)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--package", required=True, type=Path)
    parser.add_argument("--answer-key", required=True, type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    package, key = build(manifest)
    write_exclusive(args.package, package)
    write_exclusive(args.answer_key, key)
    print(json.dumps({
        "package": str(args.package),
        "answer_key": str(args.answer_key),
        "task_count": len(package["tasks"]),
        "package_sha256": package["package_sha256"],
        "answer_key_must_remain_evaluator_only": True,
    }, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
