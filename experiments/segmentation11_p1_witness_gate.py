#!/usr/bin/env python3
"""Mandatory witness-receipt gate for SEG-11 P1 evaluator unseal."""
from __future__ import annotations
import hashlib
import json
from contextlib import nullcontext
from pathlib import Path

from segmentation11_p1_run_lifecycle import _append_event, _load_events, _safe_run_id, lifecycle_lock
from segmentation11_p1_witness_receipt import verify_receipt, verify_witness_archive, require_independently_pinned_fingerprint


def _assert_policy_matches_checkpoint(policy: dict, head) -> None:
    expected = {
        "generation": head["generation"],
        "sequence": head["sequence"],
        "policy_sha256": head["policy_sha256"],
        "trust_root_public_key_sha256": head["trust_root_public_key_sha256"],
    }
    for field, value in expected.items():
        if policy.get(field) != value:
            raise ValueError("verified trust policy differs from leased monotonic checkpoint: " + field)


def _digest_file(path: Path, label: str) -> str:
    if path.is_symlink() or not path.is_file():
        raise ValueError(label + " must be a regular non-symlink file")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record_witness_receipt_legacy(run_id: str, archive: Path, receipt_path: Path,
                           signature_path: Path, public_key: Path, root: Path,
                           expected_public_key_sha256: str | None = None,
                           *, trust_policy_path: Path | None = None,
                           trust_policy_signature_path: Path | None = None,
                           trust_root_public_key: Path | None = None,
                           expected_trust_root_public_key_sha256: str | None = None,
                           expected_trust_policy_sha256: str | None = None,
                           expected_trust_policy_generation: int | None = None,
                           expected_trust_policy_sequence: int | None = None,
                           _policy_checkpoint_database: Path | None = None,
                           _expected_policy_checkpoint_sha256: str | None = None) -> dict:
    """LEGACY synthetic compatibility API; never use for a new P1 pilot."""
    _safe_run_id(run_id)
    run_dir = root / run_id
    if (_policy_checkpoint_database is None) != (_expected_policy_checkpoint_sha256 is None):
        raise ValueError("policy checkpoint database and independent checkpoint pin are required together")
    if _policy_checkpoint_database is not None:
        from segmentation11_p1_monotonic_policy_store import MonotonicPolicyStore
        lease = MonotonicPolicyStore(_policy_checkpoint_database).head_lease(
            expected_checkpoint_sha256=_expected_policy_checkpoint_sha256)
    else:
        lease = nullcontext(None)
    with lifecycle_lock(run_dir), lease as policy_head:
        events = _load_events(run_dir)
        if [event.get("event_type") for event in events] != ["RUN_OPENED", "RUN_FROZEN"]:
            raise ValueError("witness receipt can only be recorded for a frozen, not-yet-unsealed run")
        checked = verify_witness_archive(archive)
        verified = verify_receipt(archive, receipt_path, signature_path, public_key)
        require_independently_pinned_fingerprint(verified, expected_public_key_sha256)
        trust_policy_evidence = None
        supplied = (trust_policy_path, trust_policy_signature_path, trust_root_public_key,
                    expected_trust_root_public_key_sha256, expected_trust_policy_sha256,
                    expected_trust_policy_generation, expected_trust_policy_sequence)
        if any(value is not None for value in supplied):
            if any(value is None for value in supplied):
                raise ValueError("all seven independently anchored trust-policy inputs are required together")
            from segmentation11_p1_witness_trust_policy import (
                verify_trust_policy, authorize_new_evaluator_release,
            )
            verified_policy = verify_trust_policy(
                trust_policy_path, trust_policy_signature_path, trust_root_public_key,
                expected_root_public_key_sha256=expected_trust_root_public_key_sha256,
                expected_policy_sha256=expected_trust_policy_sha256,
                expected_generation=expected_trust_policy_generation,
                expected_sequence=expected_trust_policy_sequence,
            )
            if policy_head is not None:
                _assert_policy_matches_checkpoint(verified_policy, policy_head)
            authorization = authorize_new_evaluator_release(verified, verified_policy)
            trust_policy_evidence = {
                "trust_policy_sha256": verified_policy["policy_sha256"],
                "trust_root_public_key_sha256": verified_policy["trust_root_public_key_sha256"],
                "trust_policy_generation": verified_policy["generation"],
                "trust_policy_sequence": verified_policy["sequence"],
                "authorization": authorization["authorization"],
            }
        receipt = json.loads(receipt_path.read_bytes().decode("utf-8", errors="strict"))
        manifest_path = run_dir / "frozen-manifest.json"
        if manifest_path.is_symlink() or not manifest_path.is_file():
            raise ValueError("frozen manifest missing or unsafe")
        manifest = json.loads(manifest_path.read_bytes().decode("utf-8", errors="strict"))
        opened, frozen = events[0].get("payload", {}), events[1].get("payload", {})
        if checked["run_id"] != run_id or receipt.get("run_id") != run_id:
            raise ValueError("witness receipt run ID mismatch")
        if checked["manifest_sha256"] != manifest.get("manifest_sha256") or receipt.get("manifest_sha256") != manifest.get("manifest_sha256"):
            raise ValueError("witness receipt does not bind the exact frozen manifest")
        if checked["event_chain_head"] != events[-1].get("event_sha256"):
            raise ValueError("witness archive event-chain head differs from local frozen run")
        if opened.get("run_id") != run_id or frozen.get("manifest_sha256") != manifest.get("manifest_sha256"):
            raise ValueError("local run opening/freeze binding is invalid")
        archive_digest = _digest_file(archive, "audit archive")
        receipt_digest = _digest_file(receipt_path, "witness receipt")
        signature_digest = _digest_file(signature_path, "witness signature")
        payload = {
            "run_id": run_id, "manifest_sha256": manifest["manifest_sha256"],
            "archive_sha256": archive_digest, "receipt_sha256": receipt_digest,
            "signature_sha256": signature_digest,
            "witness_public_key_sha256": verified["witness_public_key_sha256"],
            "witness_identity_asserted_in_signed_receipt": verified["witness_identity"],
            "witness_verifier_id": receipt["witness_verifier_id"],
            "witness_verifier_source_sha256": receipt["witness_verifier_source_sha256"],
            "verified_archive_event_chain_head": checked["event_chain_head"],
            "custody_reference_asserted_in_signed_receipt": verified["custody_reference"],
            "timestamp_trust": verified["timestamp_trust"],
            "verification": "SIGNATURE_AND_ARCHIVE_BINDINGS_VERIFIED_BEFORE_EVALUATOR_UNSEAL",
        }
        if trust_policy_evidence is not None:
            payload.update(trust_policy_evidence)
        event = _append_event(run_dir, "WITNESS_RECEIPT_VERIFIED", payload)
        return {"ok": True, "event": event, "witness_verification": verified,
                "receipt_sha256": receipt_digest, "signature_sha256": signature_digest}


def record_witness_receipt(run_id: str, archive: Path, receipt_path: Path,
                           signature_path: Path, public_key: Path, root: Path,
                           expected_public_key_sha256: str,
                           *, trust_policy_path: Path,
                           trust_policy_signature_path: Path,
                           trust_root_public_key: Path,
                           expected_trust_root_public_key_sha256: str,
                           expected_trust_policy_sha256: str,
                           expected_trust_policy_generation: int,
                           expected_trust_policy_sequence: int,
                           policy_checkpoint_database: Path,
                           expected_policy_checkpoint_sha256: str) -> dict:
    """Formal API: independently anchored Trust Policy is mandatory."""
    return record_witness_receipt_legacy(
        run_id, archive, receipt_path, signature_path, public_key, root,
        expected_public_key_sha256,
        trust_policy_path=trust_policy_path,
        trust_policy_signature_path=trust_policy_signature_path,
        trust_root_public_key=trust_root_public_key,
        expected_trust_root_public_key_sha256=expected_trust_root_public_key_sha256,
        expected_trust_policy_sha256=expected_trust_policy_sha256,
        expected_trust_policy_generation=expected_trust_policy_generation,
        expected_trust_policy_sequence=expected_trust_policy_sequence,
        _policy_checkpoint_database=policy_checkpoint_database,
        _expected_policy_checkpoint_sha256=expected_policy_checkpoint_sha256,
    )
