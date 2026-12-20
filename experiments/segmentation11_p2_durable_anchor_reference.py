#!/usr/bin/env python3
"""Durable filesystem reference model for SEG-11 P2.

EXPERIMENT ONLY: this is not an independent trust anchor or production service.
It uses a local POSIX lock and atomic fsync/rename state replacement to exercise
crash/restart and cross-process transaction semantics without SQLite.
"""
from __future__ import annotations

import base64
import fcntl
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from segmentation11_p1_external_monotonic_anchor import (
    AnchorError, RELEASE_DECISION_SCHEMA, SCHEMA, _canonical, _sha,
)
from segmentation11_p1_witness_trust_policy import (
    SCHEMA as TRUST_POLICY_SCHEMA, public_key_fingerprint, verify_trust_policy,
)


class DurableReferenceAnchor:
    """Single-host durable transaction model; signing key is externally supplied."""

    def __init__(self, state_path: Path, signing_private_key: Path, *,
                 anchor_id: str, initial_checkpoint: str = "1" * 64,
                 policy_root_public_key: Path | None = None,
                 expected_policy_root_sha256: str | None = None):
        self.path = Path(state_path)
        self.key = Path(signing_private_key)
        self.anchor_id = anchor_id
        self.policy_root_public_key = Path(policy_root_public_key) if policy_root_public_key else None
        self.expected_policy_root_sha256 = expected_policy_root_sha256
        if self.policy_root_public_key is not None:
            actual_root_pin = public_key_fingerprint(self.policy_root_public_key)
            if actual_root_pin != expected_policy_root_sha256:
                raise AnchorError("policy root public-key fingerprint does not match service pin")
        if not anchor_id or len(anchor_id) > 256:
            raise AnchorError("anchor ID must be a non-empty bounded string")
        if self.key.is_symlink() or not self.key.is_file():
            raise AnchorError("signing key must be a regular non-symlink file")
        if len(initial_checkpoint) != 64 or any(c not in "0123456789abcdef" for c in initial_checkpoint):
            raise AnchorError("initial checkpoint must be a lowercase SHA-256 digest")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock_path = self.path.with_suffix(self.path.suffix + ".lock")
        with self._locked():
            if not self.path.exists():
                self._store({
                    "schema": "SEG11-P2-REFERENCE-STATE-02",
                    "anchor_id": anchor_id, "revision": 1, "sequence": 1,
                    "checkpoint_sha256": initial_checkpoint,
                    "active_witnesses": {}, "policy_bundle": None,
                    "operations": {}, "decisions": [],
                })
            else:
                state = self._load()
                if state["anchor_id"] != anchor_id:
                    raise AnchorError("persisted anchor identity mismatch")

    class _Lock:
        def __init__(self, path):
            self.path = path
        def __enter__(self):
            self.handle = self.path.open("a+b")
            fcntl.flock(self.handle.fileno(), fcntl.LOCK_EX)
            return self.handle
        def __exit__(self, *_):
            fcntl.flock(self.handle.fileno(), fcntl.LOCK_UN)
            self.handle.close()

    def _locked(self):
        return self._Lock(self.lock_path)

    def _load(self):
        try:
            raw = self.path.read_bytes()
            state = json.loads(raw.decode("utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise AnchorError("durable anchor state is unreadable; refusing service") from exc
        if _canonical(state) != raw:
            raise AnchorError("durable anchor state is not canonical; refusing service")
        required = {"schema", "anchor_id", "revision", "sequence",
                    "checkpoint_sha256", "active_witnesses", "policy_bundle",
                    "operations", "decisions"}
        if not isinstance(state, dict) or set(state) != required:
            raise AnchorError("durable anchor state schema mismatch")
        if state["schema"] != "SEG11-P2-REFERENCE-STATE-02" or state["anchor_id"] != self.anchor_id:
            raise AnchorError("durable anchor identity/schema mismatch")
        if type(state["revision"]) is not int or state["revision"] < 1:
            raise AnchorError("durable revision is invalid")
        if type(state["sequence"]) is not int or state["sequence"] < 1:
            raise AnchorError("durable sequence is invalid")
        for field in ("active_witnesses", "operations"):
            if not isinstance(state[field], dict):
                raise AnchorError("durable state map is invalid")
        if not isinstance(state["decisions"], list):
            raise AnchorError("durable decision log is invalid")
        digest = state["checkpoint_sha256"]
        if not isinstance(digest, str) or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
            raise AnchorError("durable checkpoint digest is invalid")
        for identity, key_digest in state["active_witnesses"].items():
            if not isinstance(identity, str) or not identity or not isinstance(key_digest, str) or len(key_digest) != 64 or any(ch not in "0123456789abcdef" for ch in key_digest):
                raise AnchorError("durable witness registry is invalid")
        if state["policy_bundle"] is None:
            if state["active_witnesses"]:
                raise AnchorError("active witnesses exist without a verified signed policy")
        else:
            self._verify_policy_bundle(state)
        for operation_id, record in state["operations"].items():
            if (not isinstance(operation_id, str) or len(operation_id) != 32
                    or any(ch not in "0123456789abcdef" for ch in operation_id)
                    or not isinstance(record, dict)
                    or set(record) != {"request_sha256", "receipt"}
                    or not isinstance(record["request_sha256"], str)
                    or len(record["request_sha256"]) != 64
                    or not isinstance(record["receipt"], dict)
                    or set(record["receipt"]) != {"body", "signature"}):
                raise AnchorError("durable idempotency registry is invalid")
        return state

    def _store(self, state):
        raw = _canonical(state)
        fd, name = tempfile.mkstemp(prefix=self.path.name + ".", dir=self.path.parent)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(raw)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(name, self.path)
            directory = os.open(self.path.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            if os.path.exists(name):
                os.unlink(name)

    def _sign(self, payload):
        raw = _canonical(payload)
        with tempfile.TemporaryDirectory() as td:
            body, sig = Path(td) / "receipt.json", Path(td) / "receipt.sig"
            body.write_bytes(raw)
            subprocess.run(
                ["openssl", "dgst", "-sha256", "-sign", str(self.key),
                 "-out", str(sig), str(body)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            return raw, sig.read_bytes()

    @staticmethod
    def _pack(receipt):
        raw, sig = receipt
        return {"body": base64.b64encode(raw).decode("ascii"),
                "signature": base64.b64encode(sig).decode("ascii")}

    @staticmethod
    def _unpack(value):
        return (base64.b64decode(value["body"], validate=True),
                base64.b64decode(value["signature"], validate=True))

    def read_anchor(self):
        with self._locked():
            state = self._load()
            return self._sign({
                "schema": SCHEMA, "anchor_id": self.anchor_id,
                "revision": state["revision"], "sequence": state["sequence"],
                "checkpoint_sha256": state["checkpoint_sha256"],
                "status": "HEAD", "operation_id": None,
            })

    def _verify_policy_bundle(self, state):
        if self.policy_root_public_key is None or not self.expected_policy_root_sha256:
            raise AnchorError("service policy root key and independent fingerprint pin are required")
        bundle = state["policy_bundle"]
        if not isinstance(bundle, dict) or set(bundle) != {
                "raw", "signature", "policy_sha256", "generation", "sequence"}:
            raise AnchorError("persisted signed policy bundle is malformed")
        try:
            raw = base64.b64decode(bundle["raw"], validate=True)
            signature = base64.b64decode(bundle["signature"], validate=True)
        except Exception as exc:
            raise AnchorError("persisted signed policy encoding is invalid") from exc
        if _sha(raw) != bundle["policy_sha256"]:
            raise AnchorError("persisted signed policy digest mismatch")
        with tempfile.TemporaryDirectory() as td:
            policy_path, signature_path = Path(td) / "policy.json", Path(td) / "policy.sig"
            policy_path.write_bytes(raw)
            signature_path.write_bytes(signature)
            try:
                verified = verify_trust_policy(
                    policy_path, signature_path, self.policy_root_public_key,
                    expected_root_public_key_sha256=self.expected_policy_root_sha256,
                    expected_policy_sha256=bundle["policy_sha256"],
                    expected_generation=bundle["generation"],
                    expected_sequence=bundle["sequence"],
                )
            except (ValueError, RuntimeError) as exc:
                raise AnchorError("persisted witness trust policy failed verification: " + str(exc)) from exc
        derived = {
            item["identity"]: item["public_key_sha256"]
            for item in verified["policy"]["witnesses"] if item["status"] == "ACTIVE"
        }
        if derived != state["active_witnesses"]:
            raise AnchorError("active witness projection differs from verified signed policy")
        return verified

    def install_signed_policy(self, policy_raw: bytes, signature: bytes):
        """Verify a root-signed policy and atomically advance policy + anchor head."""
        if not isinstance(policy_raw, bytes) or not isinstance(signature, bytes):
            raise AnchorError("signed policy must be supplied as exact bytes")
        if self.policy_root_public_key is None or not self.expected_policy_root_sha256:
            raise AnchorError("service policy root key and independent fingerprint pin are required")
        try:
            policy = json.loads(policy_raw.decode("utf-8", "strict"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise AnchorError("signed witness policy is not valid UTF-8 JSON") from exc
        if not isinstance(policy, dict) or policy.get("schema") != TRUST_POLICY_SCHEMA:
            raise AnchorError("unsupported signed witness policy")
        generation, sequence = policy.get("generation"), policy.get("sequence")
        digest = _sha(policy_raw)
        with tempfile.TemporaryDirectory() as td:
            policy_path, signature_path = Path(td) / "policy.json", Path(td) / "policy.sig"
            policy_path.write_bytes(policy_raw)
            signature_path.write_bytes(signature)
            try:
                verified = verify_trust_policy(
                    policy_path, signature_path, self.policy_root_public_key,
                    expected_root_public_key_sha256=self.expected_policy_root_sha256,
                    expected_policy_sha256=digest,
                    expected_generation=generation, expected_sequence=sequence,
                )
            except (ValueError, RuntimeError) as exc:
                raise AnchorError("new witness trust policy failed verification: " + str(exc)) from exc
        active = {
            item["identity"]: item["public_key_sha256"]
            for item in verified["policy"]["witnesses"] if item["status"] == "ACTIVE"
        }
        with self._locked():
            state = self._load()
            prior = state["policy_bundle"]
            if public_key_fingerprint(self.policy_root_public_key) != self.expected_policy_root_sha256:
                raise AnchorError("service policy root key changed before policy commit")
            if prior is not None:
                if (generation < prior["generation"]
                        or generation > prior["generation"] + 1
                        or sequence != prior["sequence"] + 1):
                    raise AnchorError("signed policy generation rollback or non-contiguous sequence")
            elif sequence != 1:
                raise AnchorError("initial signed policy sequence must be 1")
            state["policy_bundle"] = {
                "raw": base64.b64encode(policy_raw).decode("ascii"),
                "signature": base64.b64encode(signature).decode("ascii"),
                "policy_sha256": digest, "generation": generation, "sequence": sequence,
            }
            state["active_witnesses"] = active
            state["revision"] += 1
            state["sequence"] += 1
            state["checkpoint_sha256"] = _sha(_canonical({
                "previous": state["checkpoint_sha256"], "policy_sha256": digest,
                "policy_generation": generation, "policy_sequence": sequence,
                "revision": state["revision"],
            }))
            self._store(state)

    def set_witness(self, identity, key_sha256, *, active=True):
        raise AnchorError("direct witness mutation is forbidden; install a root-signed policy")

    def revoke_witness(self, identity, *, new_checkpoint=None):
        raise AnchorError("direct witness revocation is forbidden; install a root-signed policy")

    def append_release_decision(self, **request):
        required = {
            "expected_revision", "expected_sequence", "expected_checkpoint_sha256",
            "run_id", "frozen_manifest_sha256", "witness_identity",
            "witness_key_sha256", "decision_type", "operation_id",
        }
        if set(request) != required:
            raise AnchorError("release request fields do not match exact service contract")
        for field in ("expected_revision", "expected_sequence"):
            if type(request[field]) is not int or request[field] < 1:
                raise AnchorError(field + " must be a positive integer")
        for field in ("expected_checkpoint_sha256", "frozen_manifest_sha256", "witness_key_sha256"):
            if not isinstance(request[field], str) or not re.fullmatch(r"[0-9a-f]{64}", request[field]):
                raise AnchorError(field + " must be a lowercase SHA-256 digest")
        for field in ("run_id", "witness_identity"):
            value = request[field]
            if not isinstance(value, str) or not value or value.strip() != value or len(value) > 256:
                raise AnchorError(field + " must be a non-empty trimmed string of at most 256 characters")
        if request["decision_type"] != "EVALUATOR_KEY_RELEASE":
            raise AnchorError("unsupported release decision type")
        operation_id = request["operation_id"]
        if not isinstance(operation_id, str) or not re.fullmatch(r"[0-9a-f]{32}", operation_id):
            raise AnchorError("invalid operation ID")
        request_digest = _sha(_canonical(request))
        with self._locked():
            state = self._load()
            prior = state["operations"].get(operation_id)
            if prior is not None:
                if prior["request_sha256"] != request_digest:
                    raise AnchorError("idempotency key reused with different request")
                return self._unpack(prior["receipt"])

            expected = (request["expected_revision"], request["expected_sequence"],
                        request["expected_checkpoint_sha256"])
            actual = (state["revision"], state["sequence"], state["checkpoint_sha256"])
            active = state["active_witnesses"].get(request["witness_identity"])
            allowed = active == request["witness_key_sha256"]
            committed = expected == actual and allowed
            revision = state["revision"] + 1 if committed else state["revision"]
            decision_body = {
                "anchor_id": self.anchor_id, "revision": revision,
                "sequence": state["sequence"],
                "checkpoint_sha256": state["checkpoint_sha256"],
                "operation_id": operation_id, "run_id": request["run_id"],
                "frozen_manifest_sha256": request["frozen_manifest_sha256"],
                "witness_identity": request["witness_identity"],
                "witness_key_sha256": request["witness_key_sha256"],
                "decision_type": request["decision_type"],
            }
            digest = _sha(_canonical(decision_body)) if committed else None
            payload = {"schema": RELEASE_DECISION_SCHEMA, **decision_body,
                       "status": "COMMITTED" if committed else "CONFLICT",
                       "decision_sha256": digest}
            receipt = self._sign(payload)
            state["operations"][operation_id] = {
                "request_sha256": request_digest, "receipt": self._pack(receipt),
            }
            if committed:
                state["revision"] = revision
                state["decisions"].append(payload)
            self._store(state)
            return receipt

    def snapshot_for_test(self):
        """Read-only test inspection; not a network/API endpoint."""
        with self._locked():
            return self._load()
