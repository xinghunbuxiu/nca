#!/usr/bin/env python3
"""Client-side verification contract for an independent monotonic anchor.

This module defines a transport boundary only. It does not implement a remote
service, authentication, durable storage, or consensus. The remote service MUST
atomically CAS its head and durably bind idempotency keys to signed receipts.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

SCHEMA = "NCA-SEG11-P1-EXTERNAL-MONOTONIC-ANCHOR-01"
_HEX = re.compile(r"^[0-9a-f]{64}$")
_OPERATION = re.compile(r"^[0-9a-f]{32}$")


class AnchorError(ValueError):
    pass


class AnchorConflict(AnchorError):
    def __init__(self, state: "AnchorState"):
        super().__init__("external anchor compare-and-swap conflict")
        self.state = state


class AnchorTransport(Protocol):
    """Authenticated transport adapter; authentication is not supplied here."""

    def read_anchor(self) -> tuple[bytes, bytes]:
        """Return exact canonical signed-envelope bytes and detached signature."""
        ...

    def compare_and_swap(
        self, *, expected_revision: int, expected_sequence: int,
        expected_checkpoint_sha256: str, new_sequence: int,
        new_checkpoint_sha256: str, operation_id: str,
    ) -> tuple[bytes, bytes]:
        """Atomically CAS and return a signed COMMITTED or CONFLICT envelope.

        Repeating an identical request with the same operation_id MUST return
        the original signed receipt. Reusing the ID with different request
        fields MUST be rejected. The idempotency record and head update MUST
        commit atomically and survive service restart.
        """
        ...

    def append_release_decision(
        self, *, expected_revision: int, expected_sequence: int,
        expected_checkpoint_sha256: str, run_id: str,
        frozen_manifest_sha256: str, witness_identity: str,
        witness_key_sha256: str, decision_type: str, operation_id: str,
    ) -> tuple[bytes, bytes]:
        """Append a release decision in the same serialization order as policy CAS.

        The service MUST validate witness ACTIVE status from its authoritative,
        signature-verified policy state and serialize this append with policy
        CAS in the same durable transaction/consensus order.
        """
        ...


@dataclass(frozen=True)
class AnchorState:
    anchor_id: str
    revision: int
    sequence: int
    checkpoint_sha256: str
    status: str
    operation_id: str | None


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8") + b"\n"


def _require_digest(value: str, label: str) -> None:
    if not isinstance(value, str) or not _HEX.fullmatch(value):
        raise AnchorError(label + " must be a lowercase SHA-256 digest")


def _openssl(*args: str) -> bytes:
    try:
        result = subprocess.run(["openssl", *args], check=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except FileNotFoundError as exc:
        raise RuntimeError("OpenSSL CLI is required") from exc
    except subprocess.CalledProcessError as exc:
        raise AnchorError("external anchor signature verification failed") from exc
    return result.stdout


def _public_key_fingerprint(public_key: Path) -> str:
    if public_key.is_symlink() or not public_key.is_file():
        raise AnchorError("anchor verification key must be a regular non-symlink file")
    with tempfile.TemporaryDirectory() as td:
        der = Path(td) / "anchor.der"
        _openssl("pkey", "-pubin", "-in", str(public_key),
                 "-outform", "DER", "-out", str(der))
        return _sha(der.read_bytes())


def _rsa_modulus_bytes(public_key: Path) -> int:
    output = _openssl("rsa", "-pubin", "-in", str(public_key),
                       "-modulus", "-noout").decode("ascii").strip()
    if not output.startswith("Modulus="):
        raise AnchorError("cannot determine anchor RSA modulus")
    return (len(output.split("=", 1)[1]) + 1) // 2


class ExternalMonotonicAnchorClient:
    """Verifies signed anchor state and performs revision-pinned CAS requests."""

    def __init__(self, transport: AnchorTransport, signing_public_key: Path, *,
                 expected_signing_key_sha256: str, expected_anchor_id: str):
        _require_digest(expected_signing_key_sha256, "anchor signing-key fingerprint")
        if not isinstance(expected_anchor_id, str) or not expected_anchor_id.strip():
            raise AnchorError("expected anchor ID is required")
        self.transport = transport
        self.signing_public_key = Path(signing_public_key)
        actual = _public_key_fingerprint(self.signing_public_key)
        if actual != expected_signing_key_sha256:
            raise AnchorError("anchor signing-key fingerprint does not match independent pin")
        self.expected_anchor_id = expected_anchor_id

    def _verify_envelope(self, raw: bytes, signature: bytes) -> AnchorState:
        if not isinstance(raw, bytes) or not isinstance(signature, bytes):
            raise AnchorError("anchor response must contain exact bytes")
        if len(signature) != _rsa_modulus_bytes(self.signing_public_key):
            raise AnchorError("anchor signature length does not match RSA modulus")
        with tempfile.TemporaryDirectory() as td:
            body = Path(td) / "envelope.json"
            sig = Path(td) / "envelope.sig"
            body.write_bytes(raw)
            sig.write_bytes(signature)
            _openssl("dgst", "-sha256", "-verify", str(self.signing_public_key),
                     "-signature", str(sig), str(body))
        try:
            value = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise AnchorError("anchor response is not valid UTF-8 JSON") from exc
        if not isinstance(value, dict):
            raise AnchorError("anchor response must be a JSON object")
        if _canonical(value) != raw:
            raise AnchorError("anchor response is not canonical JSON with one trailing newline")
        expected = {"schema", "anchor_id", "revision", "sequence",
                    "checkpoint_sha256", "status", "operation_id"}
        if set(value) != expected:
            raise AnchorError("anchor response fields do not match the protocol schema")
        if value["schema"] != SCHEMA or value["anchor_id"] != self.expected_anchor_id:
            raise AnchorError("anchor schema or anchor identity mismatch")
        if type(value["revision"]) is not int or value["revision"] < 1:
            raise AnchorError("anchor revision must be a positive integer")
        if type(value["sequence"]) is not int or value["sequence"] < 1:
            raise AnchorError("anchor sequence must be a positive integer")
        _require_digest(value["checkpoint_sha256"], "anchor checkpoint")
        if not isinstance(value["status"], str) or value["status"] not in {"HEAD", "COMMITTED", "CONFLICT"}:
            raise AnchorError("unknown anchor response status")
        operation_id = value["operation_id"]
        if operation_id is not None and (
                not isinstance(operation_id, str) or not _OPERATION.fullmatch(operation_id)):
            raise AnchorError("invalid anchor operation ID")
        if value["status"] == "HEAD" and operation_id is not None:
            raise AnchorError("HEAD response must not contain an operation ID")
        if value["status"] != "HEAD" and operation_id is None:
            raise AnchorError("CAS response must contain an operation ID")
        return AnchorState(value["anchor_id"], value["revision"], value["sequence"],
                           value["checkpoint_sha256"], value["status"], operation_id)

    def read(self, *, expected_revision: int,
             expected_sequence: int, expected_checkpoint_sha256: str) -> AnchorState:
        if type(expected_revision) is not int or expected_revision < 1:
            raise AnchorError("expected anchor revision must be a positive integer")
        if type(expected_sequence) is not int or expected_sequence < 1:
            raise AnchorError("expected anchor sequence must be a positive integer")
        _require_digest(expected_checkpoint_sha256, "independent checkpoint pin")
        state = self._verify_envelope(*self.transport.read_anchor())
        if state.status != "HEAD" or state.operation_id is not None:
            raise AnchorError("read endpoint returned a non-HEAD response")
        if (state.revision, state.sequence, state.checkpoint_sha256) != (
                expected_revision, expected_sequence, expected_checkpoint_sha256):
            raise AnchorError("signed external anchor differs from independent expected state")
        return state

    def compare_and_swap(self, *, expected_revision: int,
                         expected_sequence: int, expected_checkpoint_sha256: str,
                         new_sequence: int, new_checkpoint_sha256: str,
                         operation_id: str) -> AnchorState:
        if type(expected_revision) is not int or expected_revision < 1:
            raise AnchorError("expected anchor revision must be a positive integer")
        if type(expected_sequence) is not int or expected_sequence < 1:
            raise AnchorError("expected anchor sequence must be a positive integer")
        if type(new_sequence) is not int or new_sequence != expected_sequence + 1:
            raise AnchorError("new anchor sequence must advance exactly once")
        _require_digest(expected_checkpoint_sha256, "expected checkpoint")
        _require_digest(new_checkpoint_sha256, "new checkpoint")
        if not isinstance(operation_id, str) or not _OPERATION.fullmatch(operation_id):
            raise AnchorError("operation ID must be 32 lowercase hexadecimal characters")
        state = self._verify_envelope(*self.transport.compare_and_swap(
            expected_revision=expected_revision,
            expected_sequence=expected_sequence,
            expected_checkpoint_sha256=expected_checkpoint_sha256,
            new_sequence=new_sequence,
            new_checkpoint_sha256=new_checkpoint_sha256,
            operation_id=operation_id,
        ))
        if state.status == "CONFLICT":
            if state.operation_id != operation_id:
                raise AnchorError("conflict receipt operation ID mismatch")
            raise AnchorConflict(state)
        if state.status != "COMMITTED" or state.operation_id != operation_id:
            raise AnchorError("CAS response is not a matching committed receipt")
        if (state.revision, state.sequence, state.checkpoint_sha256) != (
                expected_revision + 1, new_sequence, new_checkpoint_sha256):
            raise AnchorError("committed anchor receipt does not match requested transition")
        return state


RELEASE_DECISION_SCHEMA = "NCA-SEG11-P1-EXTERNAL-RELEASE-DECISION-01"


@dataclass(frozen=True)
class ReleaseDecisionReceipt:
    anchor_id: str
    revision: int
    sequence: int
    checkpoint_sha256: str
    status: str
    operation_id: str
    run_id: str
    frozen_manifest_sha256: str
    witness_identity: str
    witness_key_sha256: str
    decision_type: str
    decision_sha256: str | None
    receipt_sha256: str
    signature_sha256: str


class ExternalReleaseDecisionClient:
    """Verifies a service-serialized release decision before local key release.

    The server, not this client, must validate its authoritative active-witness
    policy and serialize this append with policy CAS in one durable order.
    """

    def __init__(self, transport: AnchorTransport, signing_public_key: Path, *,
                 expected_signing_key_sha256: str, expected_anchor_id: str):
        _require_digest(expected_signing_key_sha256, "anchor signing-key fingerprint")
        if not isinstance(expected_anchor_id, str) or not expected_anchor_id.strip():
            raise AnchorError("expected anchor ID is required")
        self.transport = transport
        self.signing_public_key = Path(signing_public_key)
        if _public_key_fingerprint(self.signing_public_key) != expected_signing_key_sha256:
            raise AnchorError("anchor signing-key fingerprint does not match independent pin")
        self.expected_anchor_id = expected_anchor_id

    def append_release_decision(
        self, *, expected_revision: int, expected_sequence: int,
        expected_checkpoint_sha256: str, run_id: str,
        frozen_manifest_sha256: str, witness_identity: str,
        witness_key_sha256: str, operation_id: str,
    ) -> ReleaseDecisionReceipt:
        if type(expected_revision) is not int or expected_revision < 1:
            raise AnchorError("expected anchor revision must be a positive integer")
        if type(expected_sequence) is not int or expected_sequence < 1:
            raise AnchorError("expected policy sequence must be a positive integer")
        _require_digest(expected_checkpoint_sha256, "expected checkpoint")
        _require_digest(frozen_manifest_sha256, "frozen manifest")
        _require_digest(witness_key_sha256, "witness key fingerprint")
        if not isinstance(run_id, str) or not run_id.strip() or len(run_id) > 256:
            raise AnchorError("run ID must be a non-empty string of at most 256 characters")
        if not isinstance(witness_identity, str) or not witness_identity.strip() or len(witness_identity) > 256:
            raise AnchorError("witness identity must be a non-empty string of at most 256 characters")
        if not isinstance(operation_id, str) or not _OPERATION.fullmatch(operation_id):
            raise AnchorError("operation ID must be 32 lowercase hexadecimal characters")

        request = {
            "expected_revision": expected_revision,
            "expected_sequence": expected_sequence,
            "expected_checkpoint_sha256": expected_checkpoint_sha256,
            "run_id": run_id,
            "frozen_manifest_sha256": frozen_manifest_sha256,
            "witness_identity": witness_identity,
            "witness_key_sha256": witness_key_sha256,
            "decision_type": "EVALUATOR_KEY_RELEASE",
            "operation_id": operation_id,
        }
        raw, signature = self.transport.append_release_decision(**request)
        if not isinstance(raw, bytes) or not isinstance(signature, bytes):
            raise AnchorError("release decision response must contain exact bytes")
        if len(signature) != _rsa_modulus_bytes(self.signing_public_key):
            raise AnchorError("release decision signature length does not match RSA modulus")
        with tempfile.TemporaryDirectory() as td:
            body, sig = Path(td) / "receipt.json", Path(td) / "receipt.sig"
            body.write_bytes(raw)
            sig.write_bytes(signature)
            _openssl("dgst", "-sha256", "-verify", str(self.signing_public_key),
                     "-signature", str(sig), str(body))
        try:
            value = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise AnchorError("release decision receipt is not valid UTF-8 JSON") from exc
        if not isinstance(value, dict) or _canonical(value) != raw:
            raise AnchorError("release decision receipt must be canonical JSON object with one trailing newline")
        fields = {
            "schema", "anchor_id", "revision", "sequence", "checkpoint_sha256",
            "status", "operation_id", "run_id", "frozen_manifest_sha256",
            "witness_identity", "witness_key_sha256", "decision_type",
            "decision_sha256",
        }
        if set(value) != fields or value["schema"] != RELEASE_DECISION_SCHEMA:
            raise AnchorError("release decision receipt schema or exact field set mismatch")
        if value["anchor_id"] != self.expected_anchor_id:
            raise AnchorError("release decision receipt anchor identity mismatch")
        for key, expected in request.items():
            if key.startswith("expected_"):
                continue
            if value[key] != expected:
                raise AnchorError("release decision receipt request binding mismatch: " + key)
        if type(value["revision"]) is not int or value["revision"] < 1:
            raise AnchorError("release decision receipt revision must be positive")
        if type(value["sequence"]) is not int or value["sequence"] < 1:
            raise AnchorError("release decision receipt sequence must be positive")
        _require_digest(value["checkpoint_sha256"], "receipt checkpoint")
        if value["status"] == "CONFLICT":
            if value["decision_sha256"] is not None:
                raise AnchorError("conflict receipt must not contain a decision digest")
            raise AnchorError("release decision conflicted with current policy head")
        if value["status"] != "COMMITTED":
            raise AnchorError("unknown release decision status")
        if (value["revision"], value["sequence"], value["checkpoint_sha256"]) != (
                expected_revision + 1, expected_sequence, expected_checkpoint_sha256):
            raise AnchorError("committed release decision is not bound to the expected anchor head")
        _require_digest(value["decision_sha256"], "release decision digest")
        decision_body = {
            "anchor_id": value["anchor_id"],
            "revision": value["revision"],
            "sequence": value["sequence"],
            "checkpoint_sha256": value["checkpoint_sha256"],
            "operation_id": value["operation_id"],
            "run_id": value["run_id"],
            "frozen_manifest_sha256": value["frozen_manifest_sha256"],
            "witness_identity": value["witness_identity"],
            "witness_key_sha256": value["witness_key_sha256"],
            "decision_type": value["decision_type"],
        }
        if _sha(_canonical(decision_body)) != value["decision_sha256"]:
            raise AnchorError("release decision digest does not match receipt contents")
        return ReleaseDecisionReceipt(
            value["anchor_id"], value["revision"], value["sequence"],
            value["checkpoint_sha256"], value["status"], value["operation_id"],
            value["run_id"], value["frozen_manifest_sha256"],
            value["witness_identity"], value["witness_key_sha256"],
            value["decision_type"], value["decision_sha256"],
            _sha(raw), _sha(signature),
        )
