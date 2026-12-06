#!/usr/bin/env python3
"""Append-only intake for blinded SEG-11 P1 candidate submissions.

This tool validates package binding and envelope shape only. It does not score.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from segmentation11_p1_package import PACKAGE_SCHEMA, digest
from segmentation11_p1_run_lifecycle import assert_intake_open, lifecycle_lock, _fsync_file, _fsync_directory

SUBMISSION_SCHEMA = "NCA-SEG11-P1-SUBMISSION-02"
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}$")


def load_and_validate_package(path: Path) -> dict:
    package = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(package, dict) or package.get("schema_version") != PACKAGE_SCHEMA:
        raise ValueError("unsupported candidate package")
    expected_keys = {"schema_version", "evidence_class", "claim_scope", "digest_profile", "tasks", "package_sha256"}
    if set(package) != expected_keys:
        raise ValueError("candidate package has missing or extra fields")
    core = {k: v for k, v in package.items() if k != "package_sha256"}
    if package["package_sha256"] != digest(core):
        raise ValueError("candidate package digest mismatch")
    if package["evidence_class"] != "SYNTHETIC_FIXTURE":
        raise ValueError("only synthetic P1 package accepted by this pilot intake")
    return package


def _accept_unlocked(package: dict, raw_submission: bytes, store: Path, run_dir: Path | None = None) -> dict:
    try:
        submission = json.loads(raw_submission.decode("utf-8", errors="strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("submission must be strict UTF-8 JSON") from exc
    if not isinstance(submission, dict):
        raise ValueError("submission envelope must be an object")
    expected = {"schema_version", "submission_id", "task_package_sha256", "responses"}
    if set(submission) != expected:
        raise ValueError("submission envelope has missing or extra fields")
    if submission["schema_version"] != SUBMISSION_SCHEMA:
        raise ValueError("unsupported submission schema")
    sid = submission["submission_id"]
    if not isinstance(sid, str) or not ID_RE.fullmatch(sid) or sid in {".", ".."}:
        raise ValueError("submission_id must be a safe non-empty identifier")
    if submission["task_package_sha256"] != package["package_sha256"]:
        raise ValueError("submission references a different candidate package")
    if run_dir is not None:
        assert_intake_open(run_dir, package["package_sha256"])
    if not isinstance(submission["responses"], list):
        raise ValueError("responses must be an array")

    store_existed = store.exists()
    store.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not store_existed:
        _fsync_directory(store.parent)
    run_dir = store / sid
    # Exclusive directory creation makes duplicate IDs fail closed.
    run_dir.mkdir(mode=0o700)
    _fsync_directory(store)
    raw_digest = hashlib.sha256(raw_submission).hexdigest()
    submission_path = run_dir / "submission.json"
    receipt_path = run_dir / "receipt.json"
    try:
        with submission_path.open("xb") as handle:
            handle.write(raw_submission)
            handle.flush()
            _fsync_file(handle.fileno(), "raw submission")
        receipt = {
            "receipt_schema": "NCA-SEG11-P1-INTAKE-RECEIPT-01",
            "submission_id": sid,
            "task_package_sha256": package["package_sha256"],
            "raw_submission_sha256": raw_digest,
            "byte_length": len(raw_submission),
            "accepted_at_utc_by_intake_host": datetime.now(timezone.utc).isoformat(),
            "timestamp_trust": "HOST_REPORTED_NOT_INDEPENDENTLY_ATTESTED",
            "evaluation_status": "NOT_EVALUATED",
        }
        with receipt_path.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(receipt, handle, ensure_ascii=False, sort_keys=True, indent=2)
            handle.write("\n")
            handle.flush()
            _fsync_file(handle.fileno(), "intake receipt")
        _fsync_directory(run_dir)
    except Exception:
        # Preserve partial intake artifacts for forensic review; never auto-delete.
        raise
    return receipt


def accept(package: dict, raw_submission: bytes, store: Path, run_dir: Path | None = None) -> dict:
    if run_dir is None:
        # Legacy isolated unit fixtures only; the supported CLI requires run_dir.
        return _accept_unlocked(package, raw_submission, store, None)
    with lifecycle_lock(run_dir):
        return _accept_unlocked(package, raw_submission, store, run_dir)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", required=True, type=Path)
    parser.add_argument("--submission", required=True, type=Path)
    parser.add_argument("--store", required=True, type=Path)
    parser.add_argument("--run-dir", required=True, type=Path, help="Required opened run directory; enforces run/package binding and freeze closure")
    args = parser.parse_args()
    package = load_and_validate_package(args.package)
    receipt = accept(package, args.submission.read_bytes(), args.store, args.run_dir)
    print(json.dumps(receipt, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
