#!/usr/bin/env python3
"""Append-only SEG-11 P1 run freeze and evaluator-unseal lifecycle.

This is a local-filesystem protocol prototype, not a secure custody service.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
from pathlib import Path

RUN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}$")


class DurabilityError(OSError):
    """An fsync failure leaves the lifecycle state uncertain; preserve its lock."""


def _fsync_file(fd: int, artifact: str) -> None:
    try:
        os.fsync(fd)
    except OSError as exc:
        raise DurabilityError("fsync failed for " + artifact) from exc


def _fsync_directory(path: Path) -> None:
    """Persist directory-entry changes on supported local POSIX filesystems."""
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise DurabilityError("cannot open directory for fsync: " + str(path)) from exc
    try:
        _fsync_file(fd, "directory " + str(path))
    finally:
        os.close(fd)


@contextmanager
def lifecycle_lock(run_dir: Path):
    """Exclusive cross-process lock for intake/freeze on one local filesystem.

    A crash may leave a stale lock. We deliberately fail closed; operators must
    preserve the run and use a new run rather than deleting evidence blindly.
    """
    if not run_dir.is_dir() or run_dir.is_symlink():
        raise ValueError("run directory must be an existing non-symlink directory")
    lock_path = run_dir / ".lifecycle.lock"
    try:
        fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise ValueError("run lifecycle lock is held or stale; preserve the run and do not remove the lock automatically") from exc
    preserve_lock = False
    try:
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(json.dumps({"pid": os.getpid(), "purpose": "SEG11_P1_INTAKE_FREEZE_EXCLUSION"}, sort_keys=True) + "\n")
                handle.flush()
                _fsync_file(handle.fileno(), "lifecycle lock")
            _fsync_directory(run_dir)
            yield
        except DurabilityError:
            preserve_lock = True
            raise
    finally:
        if not preserve_lock:
            try:
                lock_path.unlink()
                _fsync_directory(run_dir)
            except FileNotFoundError:
                pass


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_bytes(value: object) -> bytes:
    # Local protocol encoding only; explicitly not RFC 8785 JCS.
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _safe_run_id(run_id: str) -> None:
    if not isinstance(run_id, str) or not RUN_ID_RE.fullmatch(run_id) or run_id in {".", ".."}:
        raise ValueError("run_id must be a safe non-empty identifier")


def _load_events(run_dir: Path) -> list[dict]:
    path = run_dir / "events.jsonl"
    if not path.exists():
        return []
    events = []
    previous = "0" * 64
    for index, line in enumerate(path.read_bytes().splitlines(), 1):
        event = json.loads(line.decode("utf-8", errors="strict"))
        if not isinstance(event, dict) or event.get("sequence") != index:
            raise ValueError("event sequence is invalid")
        if event.get("previous_event_sha256") != previous:
            raise ValueError("event chain predecessor mismatch")
        claimed = event.get("event_sha256")
        core = {k: v for k, v in event.items() if k != "event_sha256"}
        actual = sha256(canonical_bytes(core))
        if claimed != actual:
            raise ValueError("event digest mismatch")
        previous = claimed
        events.append(event)
    return events


def _append_event(run_dir: Path, kind: str, payload: dict) -> dict:
    events = _load_events(run_dir)
    core = {
        "schema": "NCA-SEG11-P1-RUN-EVENT-01",
        "sequence": len(events) + 1,
        "event_type": kind,
        "payload": payload,
        "recorded_at_utc_by_host": datetime.now(timezone.utc).isoformat(),
        "timestamp_trust": "HOST_REPORTED_NOT_INDEPENDENTLY_ATTESTED",
        "previous_event_sha256": events[-1]["event_sha256"] if events else "0" * 64,
    }
    event = {**core, "event_sha256": sha256(canonical_bytes(core))}
    path = run_dir / "events.jsonl"
    created = not path.exists()
    with path.open("xb" if created else "ab") as handle:
        handle.write(canonical_bytes(event) + b"\n")
        handle.flush()
        _fsync_file(handle.fileno(), "event ledger")
    if created:
        _fsync_directory(run_dir)
    return event


def initialize_run(run_id: str, package_sha256: str, root: Path) -> Path:
    _safe_run_id(run_id)
    if not re.fullmatch(r"[0-9a-f]{64}", package_sha256 or ""):
        raise ValueError("package digest must be lowercase SHA-256")
    root.mkdir(parents=True, exist_ok=True)
    run_dir = root / run_id
    run_dir.mkdir(mode=0o700)
    _fsync_directory(root)
    _append_event(run_dir, "RUN_OPENED", {"run_id": run_id, "package_sha256": package_sha256})
    return run_dir


def _state(run_dir: Path) -> tuple[list[dict], dict | None, dict | None]:
    events = _load_events(run_dir)
    kinds = [event.get("event_type") for event in events]
    allowed = [
        ["RUN_OPENED"],
        ["RUN_OPENED", "RUN_FROZEN"],
        ["RUN_OPENED", "RUN_FROZEN", "EVALUATOR_UNSEALED"],
        ["RUN_OPENED", "RUN_FROZEN", "WITNESS_RECEIPT_VERIFIED"],
        ["RUN_OPENED", "RUN_FROZEN", "WITNESS_RECEIPT_VERIFIED", "EVALUATOR_UNSEALED"],
    ]
    if kinds not in allowed:
        raise ValueError("invalid run lifecycle transition sequence")
    opened = events[0] if events else None
    frozen = events[1] if len(events) >= 2 else None
    unsealed = events[-1] if events and events[-1].get("event_type") == "EVALUATOR_UNSEALED" else None
    if not opened or opened.get("payload", {}).get("run_id") != run_dir.name:
        raise ValueError("run opening event does not match run directory")
    return events, frozen, unsealed


def assert_intake_open(run_dir: Path, package_sha256: str) -> None:
    _, frozen, _ = _state(run_dir)
    events = _load_events(run_dir)
    opened = next(e for e in events if e["event_type"] == "RUN_OPENED")
    if opened["payload"]["package_sha256"] != package_sha256:
        raise ValueError("run package digest mismatch")
    if frozen:
        raise ValueError("run is frozen; intake is closed")



def _verify_reference_panel_snapshot(raw: bytes, expected_manifest_sha256: str) -> dict:
    """Verify a durable panel-ledger snapshot and its completed evaluation binding."""
    try:
        state = json.loads(raw.decode("utf-8", errors="strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("reference panel ledger is unreadable") from exc
    if (not isinstance(state, dict)
            or set(state) != {"schema", "events"}
            or state.get("schema") != "NCA-SEG11-REFERENCE-PANEL-LEDGER-01"
            or not isinstance(state.get("events"), list)):
        raise ValueError("reference panel ledger schema mismatch")
    previous = "0" * 64
    prepared, evaluated, candidate_maps = [], [], []
    for index, row in enumerate(state["events"], 1):
        if (not isinstance(row, dict)
                or set(row) != {"sequence", "previous_sha256", "event", "event_sha256"}
                or row.get("sequence") != index
                or row.get("previous_sha256") != previous
                or not isinstance(row.get("event"), dict)):
            raise ValueError("reference panel ledger chain structure is invalid")
        core = {"sequence": row["sequence"],
                "previous_sha256": row["previous_sha256"],
                "event": row["event"]}
        actual = sha256(canonical_bytes(core))
        if row.get("event_sha256") != actual:
            raise ValueError("reference panel ledger event digest mismatch")
        previous = actual
        event = row["event"]
        if (event.get("type") == "PANEL_PREPARED"
                and event.get("manifest", {}).get("manifest_sha256") == expected_manifest_sha256):
            prepared.append(event)
        if (event.get("type") == "PANEL_EVALUATED"
                and event.get("manifest_sha256") == expected_manifest_sha256):
            evaluated.append(event)
        if (event.get("type") == "CANDIDATE_COMPARISON_PRIVATE_MAP"
                and event.get("panel_manifest_sha256") == expected_manifest_sha256):
            candidate_maps.append(event)
    if len(prepared) != 1 or len(evaluated) != 1:
        raise ValueError("reference panel must have one prepared and one evaluated record")
    evaluation = evaluated[0].get("result")
    if (not isinstance(evaluation, dict)
            or evaluation.get("manifest_sha256") != expected_manifest_sha256
            or evaluation.get("adjudicated_reference_count") != 0
            or any(row.get("reference_status") != "NOT_PROMOTED"
                   for row in evaluation.get("items", {}).values())):
        raise ValueError("reference panel evaluation is not eligible for run binding")
    result_digest = sha256(canonical_bytes(evaluation))
    if evaluated[0].get("result_sha256") != result_digest:
        raise ValueError("reference panel evaluation digest mismatch")
    result = {
        "manifest_sha256": expected_manifest_sha256,
        "evaluation_sha256": result_digest,
        "prepared_event_sha256": prepared[0].get("manifest", {}).get("manifest_sha256"),
        "evaluation_event_sha256": evaluated[0].get("result_sha256"),
        "ledger_event_count": len(state["events"]),
    }
    if len(candidate_maps) > 1:
        raise ValueError("candidate comparison private map must be sealed exactly once")
    if candidate_maps:
        private = candidate_maps[0].get("candidate_manifest")
        required_private = {
            "schema", "protocol_version", "panel_manifest_sha256",
            "randomization_seed", "pairs", "identity_disclosure", "manifest_sha256",
        }
        if (not isinstance(private, dict) or set(private) != required_private
                or private.get("schema") != "NCA-SEG11-CANDIDATE-COMPARISON-01"
                or private.get("panel_manifest_sha256") != expected_manifest_sha256
                or private.get("protocol_version") != prepared[0]["manifest"].get("protocol_version")
                or private.get("identity_disclosure") != "EVALUATOR_ONLY"
                or type(private.get("randomization_seed")) is not int
                or private["randomization_seed"] < 0):
            raise ValueError("candidate comparison private map schema or panel binding mismatch")
        private_core = {key: value for key, value in private.items() if key != "manifest_sha256"}
        private_digest = sha256(canonical_bytes(private_core))
        if private.get("manifest_sha256") != private_digest:
            raise ValueError("candidate comparison private map digest mismatch")
        pairs = private.get("pairs")
        if not isinstance(pairs, list) or not pairs:
            raise ValueError("candidate comparison private map has no pairs")
        prepared_packets = prepared[0].get("reviewer_packets")
        if not isinstance(prepared_packets, dict) or not prepared_packets:
            raise ValueError("candidate comparison panel packets are missing")
        first_packet = next(iter(prepared_packets.values()))
        item_by_id = {item.get("item_id"): item for item in first_packet.get("items", [])}
        mapped_ids, pair_ids = [], set()
        for pair in pairs:
            required = {
                "pair_id", "candidate_a_item_id", "candidate_b_item_id",
                "candidate_a_sha256", "candidate_b_sha256", "context_sha256",
            }
            if not isinstance(pair, dict) or set(pair) != required:
                raise ValueError("candidate comparison private pair schema mismatch")
            a_id, b_id = pair["candidate_a_item_id"], pair["candidate_b_item_id"]
            if (not isinstance(pair["pair_id"], str) or not pair["pair_id"]
                    or pair["pair_id"] in pair_ids or not isinstance(a_id, str)
                    or not isinstance(b_id, str) or a_id == b_id):
                raise ValueError("candidate comparison private pair identity mismatch")
            pair_ids.add(pair["pair_id"])
            mapped_ids.extend([a_id, b_id])
            for field in ("candidate_a_sha256", "candidate_b_sha256", "context_sha256"):
                if not isinstance(pair[field], str) or not re.fullmatch(r"[0-9a-f]{64}", pair[field]):
                    raise ValueError("candidate comparison evidence digest is malformed")
            if a_id not in item_by_id or b_id not in item_by_id:
                raise ValueError("candidate comparison map references an unknown panel item")
            a_item, b_item = item_by_id[a_id], item_by_id[b_id]
            if (sha256(a_item["raw_text"].encode("utf-8")) != pair["candidate_a_sha256"]
                    or sha256(b_item["raw_text"].encode("utf-8")) != pair["candidate_b_sha256"]
                    or sha256(a_item["context"].encode("utf-8")) != pair["context_sha256"]
                    or sha256(b_item["context"].encode("utf-8")) != pair["context_sha256"]
                    or a_item["context"] != b_item["context"]):
                raise ValueError("candidate comparison identity map does not match panel item contents")
        panel_item_ids = set(prepared[0]["manifest"].get("item_ids", []))
        if set(mapped_ids) != panel_item_ids or len(mapped_ids) != len(panel_item_ids):
            raise ValueError("candidate comparison map does not cover the frozen panel items exactly")
        result["candidate_manifest_sha256"] = private_digest
    return result


def _reference_panel_manifest_entry(run_dir: Path, reference_panel_ledger_path: Path,
                                    reference_panel_manifest_sha256: str) -> dict:
    if not re.fullmatch(r"[0-9a-f]{64}", reference_panel_manifest_sha256 or ""):
        raise ValueError("reference panel manifest digest must be lowercase SHA-256")
    source = Path(reference_panel_ledger_path)
    if source.is_symlink() or not source.is_file():
        raise ValueError("reference panel ledger must be a regular non-symlink file")
    raw = source.read_bytes()
    details = _verify_reference_panel_snapshot(raw, reference_panel_manifest_sha256)
    evidence_path = run_dir / "reference-panel-ledger.json"
    if evidence_path.exists() or evidence_path.is_symlink():
        raise ValueError("reference panel evidence already exists; preserve the run and open a new run")
    with evidence_path.open("xb") as handle:
        handle.write(raw)
        handle.flush()
        _fsync_file(handle.fileno(), "reference panel evidence")
    _fsync_directory(run_dir)
    return {**details, "ledger_file_sha256": sha256(raw)}


def _verify_frozen_reference_panel(run_dir: Path, entry: dict) -> None:
    evidence_path = run_dir / "reference-panel-ledger.json"
    if evidence_path.is_symlink() or not evidence_path.is_file():
        raise ValueError("frozen reference panel evidence is missing or not a regular file")
    raw = evidence_path.read_bytes()
    if sha256(raw) != entry.get("ledger_file_sha256"):
        raise ValueError("frozen reference panel ledger changed after freeze")
    details = _verify_reference_panel_snapshot(raw, entry.get("manifest_sha256"))
    for key, value in details.items():
        if entry.get(key) != value:
            raise ValueError("frozen reference panel evidence binding mismatch")


def _freeze_run_locked(run_id: str, package_sha256: str, intake_store: Path, root: Path, *, reference_panel_ledger_path: Path | None = None, reference_panel_manifest_sha256: str | None = None) -> dict:
    _safe_run_id(run_id)
    run_dir = root / run_id
    events, frozen, _ = _state(run_dir)
    if frozen:
        raise ValueError("run already frozen")
    manifest_path = run_dir / "frozen-manifest.json"
    if manifest_path.exists() or manifest_path.is_symlink():
        raise ValueError("orphaned frozen manifest without RUN_FROZEN event; preserve this run and open a new run")
    opened = next(e for e in events if e["event_type"] == "RUN_OPENED")
    if opened["payload"] != {"run_id": run_id, "package_sha256": package_sha256}:
        raise ValueError("run/package binding mismatch")

    submissions = []
    if not intake_store.is_dir() or intake_store.is_symlink():
        raise ValueError("run intake store must be an existing non-symlink directory")
    for submission_dir in sorted(intake_store.iterdir()):
        if submission_dir.is_symlink() or not submission_dir.is_dir():
            raise ValueError("unexpected non-directory or symlink in run intake store")
        receipt_path = submission_dir / "receipt.json"
        raw_path = submission_dir / "submission.json"
        if receipt_path.is_symlink() or raw_path.is_symlink() or not receipt_path.is_file() or not raw_path.is_file():
            raise ValueError("incomplete intake directory; refusing to freeze")
        receipt_raw = receipt_path.read_bytes()
        receipt = json.loads(receipt_raw.decode("utf-8", errors="strict"))
        sid = receipt.get("submission_id")
        if not isinstance(sid, str) or not RUN_ID_RE.fullmatch(sid) or sid != submission_dir.name:
            raise ValueError("intake directory name does not match safe receipt submission ID")
        if receipt.get("task_package_sha256") != package_sha256:
            raise ValueError("intake receipt package mismatch")
        raw = raw_path.read_bytes()
        if sha256(raw) != receipt.get("raw_submission_sha256") or len(raw) != receipt.get("byte_length"):
            raise ValueError("submission bytes do not match intake receipt")
        envelope = json.loads(raw.decode("utf-8", errors="strict"))
        if envelope.get("submission_id") != sid:
            raise ValueError("submission/receipt ID mismatch")
        if envelope.get("task_package_sha256") != package_sha256:
            raise ValueError("submission package mismatch")
        submissions.append({
            "submission_id": sid,
            "raw_submission_sha256": sha256(raw),
            "receipt_sha256": sha256(receipt_raw),
            "byte_length": len(raw),
        })
    ids = [s["submission_id"] for s in submissions]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate submission IDs in frozen intake")
    reference_panel_entry = None
    if reference_panel_ledger_path is not None or reference_panel_manifest_sha256 is not None:
        if reference_panel_ledger_path is None or reference_panel_manifest_sha256 is None:
            raise ValueError("reference panel ledger path and manifest digest must be supplied together")
        reference_panel_entry = _reference_panel_manifest_entry(
            run_dir, reference_panel_ledger_path, reference_panel_manifest_sha256)
    manifest_core = {
        "schema": "NCA-SEG11-P1-FROZEN-MANIFEST-01",
        "run_id": run_id,
        "package_sha256": package_sha256,
        "submission_count": len(submissions),
        "submissions": submissions,
        "intake_close_event_sequence": len(events) + 1,
    }
    if reference_panel_entry is not None:
        manifest_core["reference_panel"] = reference_panel_entry
    manifest = {**manifest_core, "manifest_sha256": sha256(canonical_bytes(manifest_core))}
    manifest_path = run_dir / "frozen-manifest.json"
    with manifest_path.open("xb") as handle:
        handle.write(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2).encode("utf-8") + b"\n")
        handle.flush()
        _fsync_file(handle.fileno(), "frozen manifest")
    _fsync_directory(run_dir)
    event = _append_event(run_dir, "RUN_FROZEN", {
        "manifest_sha256": manifest["manifest_sha256"],
        "manifest_file_sha256": sha256(manifest_path.read_bytes()),
        "submission_count": len(submissions),
    })
    return {"manifest": manifest, "freeze_event": event}


def freeze_run(run_id: str, package_sha256: str, intake_store: Path, root: Path, *,
              reference_panel_ledger_path: Path | None = None,
              reference_panel_manifest_sha256: str | None = None) -> dict:
    _safe_run_id(run_id)
    with lifecycle_lock(root / run_id):
        return _freeze_run_locked(
            run_id, package_sha256, intake_store, root,
            reference_panel_ledger_path=reference_panel_ledger_path,
            reference_panel_manifest_sha256=reference_panel_manifest_sha256)


def _unseal_after_freeze_locked(run_id: str, expected_manifest_sha256: str, root: Path, intake_store: Path, evaluator_identity: str, *, release_decision_callback=None) -> dict:
    _safe_run_id(run_id)
    if not isinstance(evaluator_identity, str) or not evaluator_identity.strip():
        raise ValueError("evaluator identity is required")
    run_dir = root / run_id
    _, frozen, unsealed = _state(run_dir)
    if not frozen:
        raise ValueError("cannot unseal before freeze")
    if unsealed:
        raise ValueError("evaluator already unsealed")
    manifest_path = run_dir / "frozen-manifest.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValueError("frozen manifest is missing or not a regular file")
    manifest_raw = manifest_path.read_bytes()
    manifest = json.loads(manifest_raw.decode("utf-8", errors="strict"))
    if manifest.get("schema") != "NCA-SEG11-P1-FROZEN-MANIFEST-01" or manifest.get("run_id") != run_id:
        raise ValueError("frozen manifest schema or run ID mismatch")
    if manifest.get("package_sha256") != next(e for e in _load_events(run_dir) if e["event_type"] == "RUN_OPENED")["payload"]["package_sha256"]:
        raise ValueError("frozen manifest package binding mismatch")
    if manifest.get("manifest_sha256") != expected_manifest_sha256:
        raise ValueError("frozen manifest digest mismatch")
    core = {k: v for k, v in manifest.items() if k != "manifest_sha256"}
    if sha256(canonical_bytes(core)) != expected_manifest_sha256:
        raise ValueError("frozen manifest integrity failure")
    if frozen["payload"].get("manifest_sha256") != expected_manifest_sha256:
        raise ValueError("freeze event does not bind requested manifest")
    if frozen["payload"].get("manifest_file_sha256") != sha256(manifest_raw):
        raise ValueError("frozen manifest file bytes changed after freeze")
    manifest_submissions = manifest.get("submissions")
    if not isinstance(manifest_submissions, list) or manifest.get("submission_count") != len(manifest_submissions):
        raise ValueError("frozen manifest submission count mismatch")
    reference_panel_entry = manifest.get("reference_panel")
    if reference_panel_entry is not None:
        if not isinstance(reference_panel_entry, dict):
            raise ValueError("frozen reference panel entry is malformed")
        _verify_frozen_reference_panel(run_dir, reference_panel_entry)
    if not intake_store.is_dir() or intake_store.is_symlink():
        raise ValueError("run intake store must be an existing non-symlink directory")
    for item in manifest_submissions:
        if not isinstance(item, dict):
            raise ValueError("frozen manifest submission entry must be an object")
        sid = item.get("submission_id")
        if not isinstance(sid, str) or not RUN_ID_RE.fullmatch(sid) or sid in {".", ".."}:
            raise ValueError("frozen manifest contains an unsafe submission ID")
        submission_dir = intake_store / sid
        submission_path = submission_dir / "submission.json"
        receipt_path = submission_dir / "receipt.json"
        if submission_dir.is_symlink() or not submission_dir.is_dir():
            raise ValueError("frozen submission directory is missing or not a regular directory")
        if submission_path.is_symlink() or receipt_path.is_symlink() or not submission_path.is_file() or not receipt_path.is_file():
            raise ValueError("frozen submission or receipt is missing or not a regular file")
        if sha256(submission_path.read_bytes()) != item["raw_submission_sha256"]:
            raise ValueError("frozen submission changed after freeze")
        if sha256(receipt_path.read_bytes()) != item["receipt_sha256"]:
            raise ValueError("frozen intake receipt changed after freeze")
    payload = {
        "manifest_sha256": expected_manifest_sha256,
        "evaluator_identity_asserted_by_operator": evaluator_identity,
        "answer_key_location": "OUT_OF_BAND_EVALUATOR_CONTROLLED_STORAGE",
    }
    # The external decision is requested only after every local frozen-run
    # integrity check has passed, immediately before the unseal event append.
    if release_decision_callback is not None:
        payload["external_release_decision"] = release_decision_callback()
    return _append_event(run_dir, "EVALUATOR_UNSEALED", payload)


def unseal_for_evaluator_legacy(run_id: str, expected_manifest_sha256: str, root: Path, intake_store: Path, evaluator_identity: str) -> dict:
    """Historical compatibility path only; never use for a new P1 pilot."""
    run_dir = root / run_id
    with lifecycle_lock(run_dir):
        events, frozen, unsealed = _state(run_dir)
        if len(events) == 1:
            # Preserve the historical, precise pre-freeze diagnostic.
            return _unseal_after_freeze_locked(run_id, expected_manifest_sha256, root, intake_store, evaluator_identity)
        if len(events) != 2 or events[-1].get("event_type") != "RUN_FROZEN":
            raise ValueError("legacy unseal is permitted only for an unwitnessed historical run")
        return _unseal_after_freeze_locked(run_id, expected_manifest_sha256, root, intake_store, evaluator_identity)


def _unseal_for_evaluator_impl(run_id: str, expected_manifest_sha256: str, root: Path, intake_store: Path,
                          evaluator_identity: str, archive: Path, witness_receipt: Path,
                          witness_signature: Path, witness_public_key: Path,
                          expected_witness_public_key_sha256: str | None = None,
                          *, trust_policy_path: Path | None = None,
                          trust_policy_signature_path: Path | None = None,
                          trust_root_public_key: Path | None = None,
                          expected_trust_root_public_key_sha256: str | None = None,
                          expected_trust_policy_sha256: str | None = None,
                          expected_trust_policy_generation: int | None = None,
                          expected_trust_policy_sequence: int | None = None,
                          policy_checkpoint_database: Path | None = None,
                          expected_policy_checkpoint_sha256: str | None = None,
                          external_release_decision_client=None,
                          expected_external_anchor_revision: int | None = None,
                          external_release_operation_id: str | None = None) -> dict:
    """Strict P1 unseal with an optional externally serialized release decision."""
    _safe_run_id(run_id)
    # Local import avoids a module cycle: the gate itself uses lifecycle primitives.
    from segmentation11_p1_witness_receipt import (
        verify_receipt, verify_witness_archive, require_independently_pinned_fingerprint,
    )
    if (policy_checkpoint_database is None) != (expected_policy_checkpoint_sha256 is None):
        raise ValueError("policy checkpoint database and independent checkpoint pin are required together")
    external_args = (external_release_decision_client, expected_external_anchor_revision,
                     external_release_operation_id)
    if any(value is not None for value in external_args) and any(value is None for value in external_args):
        raise ValueError("external release client, expected anchor revision, and operation ID are required together")
    if external_release_decision_client is not None:
        if type(expected_external_anchor_revision) is not int or expected_external_anchor_revision < 1:
            raise ValueError("expected external anchor revision must be a positive integer")
        if policy_checkpoint_database is None:
            raise ValueError("external release decision requires the independently pinned local policy checkpoint")
    if policy_checkpoint_database is not None:
        from segmentation11_p1_monotonic_policy_store import MonotonicPolicyStore
        lease = MonotonicPolicyStore(policy_checkpoint_database).head_lease(
            expected_checkpoint_sha256=expected_policy_checkpoint_sha256)
    else:
        lease = nullcontext(None)
    run_dir = root / run_id
    # Lock order is always run lifecycle lock, then the shared policy-head lease.
    with lifecycle_lock(run_dir), lease as policy_head:
        events, frozen, unsealed = _state(run_dir)
        kinds = [event.get("event_type") for event in events]
        if kinds != ["RUN_OPENED", "RUN_FROZEN", "WITNESS_RECEIPT_VERIFIED"]:
            raise ValueError("strict evaluator unseal requires a verified witness receipt event")
        witness_payload = events[2].get("payload", {})
        if witness_payload.get("manifest_sha256") != expected_manifest_sha256:
            raise ValueError("witness event does not bind requested frozen manifest")
        for artifact_path, label in ((archive, "audit archive"), (witness_receipt, "witness receipt"),
                                      (witness_signature, "witness signature"), (witness_public_key, "witness public key")):
            if artifact_path.is_symlink() or not artifact_path.is_file():
                raise ValueError(label + " must be a regular non-symlink file")
        checked = verify_witness_archive(archive)
        verified = verify_receipt(archive, witness_receipt, witness_signature, witness_public_key)
        require_independently_pinned_fingerprint(verified, expected_witness_public_key_sha256)
        supplied = (trust_policy_path, trust_policy_signature_path, trust_root_public_key,
                    expected_trust_root_public_key_sha256, expected_trust_policy_sha256,
                    expected_trust_policy_generation, expected_trust_policy_sequence)
        recorded_policy_fields = ("trust_policy_sha256", "trust_root_public_key_sha256",
                                  "trust_policy_generation", "trust_policy_sequence", "authorization")
        has_recorded_policy = any(field in witness_payload for field in recorded_policy_fields)
        if any(value is not None for value in supplied) or has_recorded_policy:
            if any(value is None for value in supplied):
                raise ValueError("all seven independently anchored trust-policy inputs are required for strict evaluator release")
            from segmentation11_p1_witness_trust_policy import verify_trust_policy, authorize_new_evaluator_release
            verified_policy = verify_trust_policy(
                trust_policy_path, trust_policy_signature_path, trust_root_public_key,
                expected_root_public_key_sha256=expected_trust_root_public_key_sha256,
                expected_policy_sha256=expected_trust_policy_sha256,
                expected_generation=expected_trust_policy_generation,
                expected_sequence=expected_trust_policy_sequence,
            )
            if policy_head is not None:
                checkpoint_fields = {
                    "generation": policy_head["generation"],
                    "sequence": policy_head["sequence"],
                    "policy_sha256": policy_head["policy_sha256"],
                    "trust_root_public_key_sha256": policy_head["trust_root_public_key_sha256"],
                }
                for field, value in checkpoint_fields.items():
                    if verified_policy.get(field) != value:
                        raise ValueError("verified trust policy differs from leased monotonic checkpoint: " + field)
            authorization = authorize_new_evaluator_release(verified, verified_policy)
            expected_evidence = {
                "trust_policy_sha256": verified_policy["policy_sha256"],
                "trust_root_public_key_sha256": verified_policy["trust_root_public_key_sha256"],
                "trust_policy_generation": verified_policy["generation"],
                "trust_policy_sequence": verified_policy["sequence"],
                "authorization": authorization["authorization"],
            }
            for field, value in expected_evidence.items():
                if witness_payload.get(field) != value:
                    raise ValueError("witness event trust-policy binding differs from current verified policy: " + field)
        actual_digests = {
            "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
            "receipt_sha256": hashlib.sha256(witness_receipt.read_bytes()).hexdigest(),
            "signature_sha256": hashlib.sha256(witness_signature.read_bytes()).hexdigest(),
        }
        for field, actual in actual_digests.items():
            if witness_payload.get(field) != actual:
                raise ValueError("witness " + field + " changed after receipt verification")
        if checked.get("run_id") != run_id or verified.get("run_id") != run_id:
            raise ValueError("witness artifacts belong to a different run")
        if checked.get("manifest_sha256") != expected_manifest_sha256:
            raise ValueError("witness archive manifest differs from requested frozen manifest")
        signed_event_bindings = {
            "witness_public_key_sha256": "witness_public_key_sha256",
            "witness_identity_asserted_in_signed_receipt": "witness_identity",
            "witness_verifier_id": "witness_verifier_id",
            "witness_verifier_source_sha256": "witness_verifier_source_sha256",
            "custody_reference_asserted_in_signed_receipt": "custody_reference",
            "timestamp_trust": "timestamp_trust",
        }
        for event_field, verified_field in signed_event_bindings.items():
            if witness_payload.get(event_field) != verified.get(verified_field):
                raise ValueError("witness event binding differs from signed receipt: " + event_field)
        if witness_payload.get("verified_archive_event_chain_head") != checked.get("event_chain_head"):
            raise ValueError("witness archive event-chain head changed after receipt verification")

        release_decision_callback = None
        if external_release_decision_client is not None:
            if policy_head is None:
                raise ValueError("external release decision requires an active monotonic policy-head lease")

            def release_decision_callback():
                receipt = external_release_decision_client.append_release_decision(
                    expected_revision=expected_external_anchor_revision,
                    expected_sequence=policy_head["sequence"],
                    expected_checkpoint_sha256=policy_head["checkpoint_sha256"],
                    run_id=run_id,
                    frozen_manifest_sha256=expected_manifest_sha256,
                    witness_identity=verified["witness_identity"],
                    witness_key_sha256=verified["witness_public_key_sha256"],
                    operation_id=external_release_operation_id,
                )
                return {
                    "schema": "NCA-SEG11-P1-EXTERNAL-RELEASE-DECISION-01",
                    "anchor_id": receipt.anchor_id,
                    "revision": receipt.revision,
                    "policy_sequence": receipt.sequence,
                    "checkpoint_sha256": receipt.checkpoint_sha256,
                    "status": receipt.status,
                    "operation_id": receipt.operation_id,
                    "run_id": receipt.run_id,
                    "frozen_manifest_sha256": receipt.frozen_manifest_sha256,
                    "witness_identity": receipt.witness_identity,
                    "witness_key_sha256": receipt.witness_key_sha256,
                    "decision_type": receipt.decision_type,
                    "decision_sha256": receipt.decision_sha256,
                    "receipt_sha256": receipt.receipt_sha256,
                    "signature_sha256": receipt.signature_sha256,
                    "verification": "SIGNED_EXTERNAL_ATOMIC_RELEASE_DECISION_VERIFIED",
                }

        return _unseal_after_freeze_locked(
            run_id, expected_manifest_sha256, root, intake_store,
            evaluator_identity, release_decision_callback=release_decision_callback)



def unseal_for_evaluator_witness_legacy(run_id: str, expected_manifest_sha256: str, root: Path,
                                        intake_store: Path, evaluator_identity: str, archive: Path,
                                        witness_receipt: Path, witness_signature: Path,
                                        witness_public_key: Path,
                                        expected_witness_public_key_sha256: str) -> dict:
    """Historical witness-key-only path; synthetic compatibility tests only."""
    return _unseal_for_evaluator_impl(
        run_id, expected_manifest_sha256, root, intake_store, evaluator_identity,
        archive, witness_receipt, witness_signature, witness_public_key,
        expected_witness_public_key_sha256,
    )


def unseal_for_evaluator(run_id: str, expected_manifest_sha256: str, root: Path,
                          intake_store: Path, evaluator_identity: str, archive: Path,
                          witness_receipt: Path, witness_signature: Path,
                          witness_public_key: Path,
                          expected_witness_public_key_sha256: str,
                          *, trust_policy_path: Path,
                          trust_policy_signature_path: Path,
                          trust_root_public_key: Path,
                          expected_trust_root_public_key_sha256: str,
                          expected_trust_policy_sha256: str,
                          expected_trust_policy_generation: int,
                          expected_trust_policy_sequence: int,
                          policy_checkpoint_database: Path,
                          expected_policy_checkpoint_sha256: str) -> dict:
    """Local-checkpoint reference unseal only; not an externally anchored pilot path."""
    return _unseal_for_evaluator_impl(
        run_id, expected_manifest_sha256, root, intake_store, evaluator_identity,
        archive, witness_receipt, witness_signature, witness_public_key,
        expected_witness_public_key_sha256,
        trust_policy_path=trust_policy_path,
        trust_policy_signature_path=trust_policy_signature_path,
        trust_root_public_key=trust_root_public_key,
        expected_trust_root_public_key_sha256=expected_trust_root_public_key_sha256,
        expected_trust_policy_sha256=expected_trust_policy_sha256,
        expected_trust_policy_generation=expected_trust_policy_generation,
        expected_trust_policy_sequence=expected_trust_policy_sequence,
        policy_checkpoint_database=policy_checkpoint_database,
        expected_policy_checkpoint_sha256=expected_policy_checkpoint_sha256,
    )

def unseal_for_evaluator_with_external_anchor(
        run_id: str, expected_manifest_sha256: str, root: Path, intake_store: Path,
        evaluator_identity: str, archive: Path, witness_receipt: Path,
        witness_signature: Path, witness_public_key: Path,
        expected_witness_public_key_sha256: str, *,
        trust_policy_path: Path, trust_policy_signature_path: Path,
        trust_root_public_key: Path, expected_trust_root_public_key_sha256: str,
        expected_trust_policy_sha256: str, expected_trust_policy_generation: int,
        expected_trust_policy_sequence: int, policy_checkpoint_database: Path,
        expected_policy_checkpoint_sha256: str,
        external_release_decision_client,
        expected_external_anchor_revision: int,
        external_release_operation_id: str) -> dict:
    """Formal release path: local witness/policy checks plus external atomic authorization.

    The external decision is requested only after local frozen-run integrity checks
    pass, immediately before EVALUATOR_UNSEALED is appended. A retry after an
    uncertain response must reuse the exact same operation ID and request.
    """
    return _unseal_for_evaluator_impl(
        run_id, expected_manifest_sha256, root, intake_store, evaluator_identity,
        archive, witness_receipt, witness_signature, witness_public_key,
        expected_witness_public_key_sha256,
        trust_policy_path=trust_policy_path,
        trust_policy_signature_path=trust_policy_signature_path,
        trust_root_public_key=trust_root_public_key,
        expected_trust_root_public_key_sha256=expected_trust_root_public_key_sha256,
        expected_trust_policy_sha256=expected_trust_policy_sha256,
        expected_trust_policy_generation=expected_trust_policy_generation,
        expected_trust_policy_sequence=expected_trust_policy_sequence,
        policy_checkpoint_database=policy_checkpoint_database,
        expected_policy_checkpoint_sha256=expected_policy_checkpoint_sha256,
        external_release_decision_client=external_release_decision_client,
        expected_external_anchor_revision=expected_external_anchor_revision,
        external_release_operation_id=external_release_operation_id,
    )


def _load_external_anchor_transport(factory_spec: str):
    import importlib

    if not isinstance(factory_spec, str) or ":" not in factory_spec:
        raise ValueError("transport factory must use module.path:callable syntax")
    module_name, attribute_name = factory_spec.split(":", 1)
    if not module_name or not attribute_name:
        raise ValueError("transport factory must use module.path:callable syntax")
    factory = getattr(importlib.import_module(module_name), attribute_name, None)
    if not callable(factory):
        raise TypeError("configured external anchor transport factory is not callable")
    return factory()


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    op = sub.add_parser("open")
    op.add_argument("--run-id", required=True)
    op.add_argument("--package-sha256", required=True)
    op.add_argument("--root", required=True, type=Path)
    fr = sub.add_parser("freeze")
    fr.add_argument("--run-id", required=True)
    fr.add_argument("--package-sha256", required=True)
    fr.add_argument("--intake-store", required=True, type=Path)
    fr.add_argument("--root", required=True, type=Path)
    un = sub.add_parser("unseal")
    un.add_argument("--run-id", required=True)
    un.add_argument("--manifest-sha256", required=True)
    un.add_argument("--evaluator-identity", required=True)
    un.add_argument("--intake-store", required=True, type=Path)
    un.add_argument("--root", required=True, type=Path)
    un.add_argument("--archive", required=True, type=Path)
    un.add_argument("--witness-receipt", required=True, type=Path)
    un.add_argument("--witness-signature", required=True, type=Path)
    un.add_argument("--witness-public-key", required=True, type=Path)
    un.add_argument("--expected-witness-public-key-sha256", required=True,
                    help="Fingerprint obtained from an independently authenticated trust channel")
    un.add_argument("--trust-policy", required=True, type=Path)
    un.add_argument("--trust-policy-signature", required=True, type=Path)
    un.add_argument("--trust-root-public-key", required=True, type=Path)
    un.add_argument("--expected-trust-root-public-key-sha256", required=True)
    un.add_argument("--expected-trust-policy-sha256", required=True)
    un.add_argument("--expected-trust-policy-generation", required=True, type=int)
    un.add_argument("--expected-trust-policy-sequence", required=True, type=int)
    un.add_argument("--policy-checkpoint-database", required=True, type=Path)
    un.add_argument("--expected-policy-checkpoint-sha256", required=True)
    un.add_argument("--external-anchor-transport-factory", required=True,
                    help="Authenticated transport factory as module.path:callable")
    un.add_argument("--external-anchor-signing-public-key", required=True, type=Path)
    un.add_argument("--expected-external-anchor-signing-key-sha256", required=True)
    un.add_argument("--expected-external-anchor-id", required=True)
    un.add_argument("--expected-external-anchor-revision", required=True, type=int)
    un.add_argument("--external-release-operation-id", required=True,
                    help="32 lowercase hex characters; reuse exactly after uncertain timeout")
    args = parser.parse_args()
    if args.command == "open":
        result = {"run_dir": str(initialize_run(args.run_id, args.package_sha256, args.root))}
    elif args.command == "freeze":
        result = freeze_run(args.run_id, args.package_sha256, args.intake_store, args.root)
    else:
        from segmentation11_p1_witness_gate import record_witness_receipt
        kinds = [event.get("event_type") for event in _load_events(args.root / args.run_id)]
        if kinds == ["RUN_OPENED", "RUN_FROZEN"]:
            record_witness_receipt(
                args.run_id, args.archive, args.witness_receipt, args.witness_signature,
                args.witness_public_key, args.root, args.expected_witness_public_key_sha256,
                trust_policy_path=args.trust_policy,
                trust_policy_signature_path=args.trust_policy_signature,
                trust_root_public_key=args.trust_root_public_key,
                expected_trust_root_public_key_sha256=args.expected_trust_root_public_key_sha256,
                expected_trust_policy_sha256=args.expected_trust_policy_sha256,
                expected_trust_policy_generation=args.expected_trust_policy_generation,
                expected_trust_policy_sequence=args.expected_trust_policy_sequence,
                policy_checkpoint_database=args.policy_checkpoint_database,
                expected_policy_checkpoint_sha256=args.expected_policy_checkpoint_sha256,
            )
        elif kinds != ["RUN_OPENED", "RUN_FROZEN", "WITNESS_RECEIPT_VERIFIED"]:
            raise ValueError("CLI unseal requires an opened, frozen run with one verified witness receipt")

        from segmentation11_p1_external_monotonic_anchor import ExternalReleaseDecisionClient
        transport = _load_external_anchor_transport(args.external_anchor_transport_factory)
        release_client = ExternalReleaseDecisionClient(
            transport, args.external_anchor_signing_public_key,
            expected_signing_key_sha256=args.expected_external_anchor_signing_key_sha256,
            expected_anchor_id=args.expected_external_anchor_id,
        )
        result = unseal_for_evaluator_with_external_anchor(
            args.run_id, args.manifest_sha256, args.root, args.intake_store,
            args.evaluator_identity, args.archive, args.witness_receipt,
            args.witness_signature, args.witness_public_key,
            args.expected_witness_public_key_sha256,
            trust_policy_path=args.trust_policy,
            trust_policy_signature_path=args.trust_policy_signature,
            trust_root_public_key=args.trust_root_public_key,
            expected_trust_root_public_key_sha256=args.expected_trust_root_public_key_sha256,
            expected_trust_policy_sha256=args.expected_trust_policy_sha256,
            expected_trust_policy_generation=args.expected_trust_policy_generation,
            expected_trust_policy_sequence=args.expected_trust_policy_sequence,
            policy_checkpoint_database=args.policy_checkpoint_database,
            expected_policy_checkpoint_sha256=args.expected_policy_checkpoint_sha256,
            external_release_decision_client=release_client,
            expected_external_anchor_revision=args.expected_external_anchor_revision,
            external_release_operation_id=args.external_release_operation_id,
        )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
