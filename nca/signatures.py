"""Public-key evidence signatures and externally anchored per-source chains.

Ed25519 operations are delegated to the maintained cryptography package.
Private keys are never serialized by this module or included in envelopes.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)


def _canonical(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def _day(value: str) -> date:
    if not isinstance(value, str) or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value) is None:
        raise ValueError("dates must use canonical ISO YYYY-MM-DD format")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("dates must use canonical ISO YYYY-MM-DD format") from exc
    if parsed.isoformat() != value:
        raise ValueError("dates must use canonical ISO YYYY-MM-DD format")
    return parsed


def generate_keypair() -> tuple[Ed25519PrivateKey, bytes]:
    """Generate a private key and its raw 32-byte public key."""
    private_key = Ed25519PrivateKey.generate()
    public_bytes = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return private_key, public_bytes


@dataclass(frozen=True)
class PublicKeyRecord:
    source_id: str
    key_id: str
    public_key: bytes
    active_from: str = "1970-01-01"
    revoked_at: str | None = None
    compromised_from: str | None = None

    def __post_init__(self) -> None:
        if not self.source_id or not self.key_id:
            raise ValueError("source_id and key_id are required")
        if len(self.public_key) != 32:
            raise ValueError("Ed25519 public keys must be exactly 32 raw bytes")
        active = _day(self.active_from)
        if self.revoked_at is not None:
            revoked = _day(self.revoked_at)
            if revoked < active:
                raise ValueError("revoked_at cannot precede active_from")
        if self.compromised_from is not None:
            compromised = _day(self.compromised_from)
            if compromised < active:
                raise ValueError("compromised_from cannot precede active_from")


@dataclass(frozen=True)
class EvidenceEnvelope:
    schema_version: int
    source_id: str
    key_id: str
    sequence: int
    issued_at: str
    payload_json: str
    payload_sha256: str
    previous_hash: str | None
    signature_b64: str

    def unsigned_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "source_id": self.source_id,
            "key_id": self.key_id,
            "sequence": self.sequence,
            "issued_at": self.issued_at,
            "payload_json": self.payload_json,
            "payload_sha256": self.payload_sha256,
            "previous_hash": self.previous_hash,
        }

    def to_dict(self) -> dict[str, Any]:
        return {**self.unsigned_dict(), "signature_b64": self.signature_b64}

    def envelope_hash(self) -> str:
        return hashlib.sha256(_canonical(self.to_dict()).encode("utf-8")).hexdigest()

    def payload(self) -> Any:
        return json.loads(self.payload_json)


@dataclass(frozen=True)
class Verification:
    status: str
    trusted_now: bool
    evidence_hash: str | None
    reason: str


@dataclass(frozen=True)
class ChainAnchor:
    """A checkpoint retained outside the chain being verified.

    The caller is responsible for obtaining this checkpoint from a trusted,
    independently retained location.
    """
    source_id: str
    sequence: int
    envelope_hash: str


@dataclass(frozen=True)
class ChainVerification:
    results: tuple[Verification, ...]
    anchor_status: str
    anchor_reason: str


def create_envelope(
    private_key: Ed25519PrivateKey,
    source_id: str,
    key_id: str,
    sequence: int,
    issued_at: str,
    payload: Any,
    previous_hash: str | None = None,
) -> EvidenceEnvelope:
    if not source_id or not key_id:
        raise ValueError("source_id and key_id are required")
    if sequence < 1:
        raise ValueError("sequence must be >= 1")
    _day(issued_at)
    payload_json = _canonical(payload)
    unsigned = {
        "schema_version": 1,
        "source_id": source_id,
        "key_id": key_id,
        "sequence": sequence,
        "issued_at": issued_at,
        "payload_json": payload_json,
        "payload_sha256": hashlib.sha256(payload_json.encode("utf-8")).hexdigest(),
        "previous_hash": previous_hash,
    }
    signature = private_key.sign(_canonical(unsigned).encode("utf-8"))
    return EvidenceEnvelope(**unsigned, signature_b64=base64.b64encode(signature).decode("ascii"))


def verify_envelope(
    envelope: EvidenceEnvelope,
    key_record: PublicKeyRecord | None,
    as_of: str,
    expected_sequence: int = 1,
    expected_previous_hash: str | None = None,
) -> Verification:
    now = _day(as_of)
    try:
        issued = _day(envelope.issued_at)
        parsed_payload = json.loads(envelope.payload_json)
        if _canonical(parsed_payload) != envelope.payload_json:
            return Verification("INVALID_PAYLOAD", False, None, "payload JSON is not canonical")
        digest = hashlib.sha256(envelope.payload_json.encode("utf-8")).hexdigest()
        if digest != envelope.payload_sha256:
            return Verification("INVALID_PAYLOAD", False, None, "payload digest does not match")
    except (TypeError, ValueError, json.JSONDecodeError):
        return Verification("INVALID_PAYLOAD", False, None, "payload or date cannot be validated")

    if envelope.schema_version != 1:
        return Verification("UNSUPPORTED_SCHEMA", False, None, "unsupported envelope schema")
    if issued > now:
        return Verification("FUTURE_EVIDENCE", False, None, "evidence is dated after verification time")
    if envelope.sequence != expected_sequence or envelope.previous_hash != expected_previous_hash:
        return Verification("INVALID_CHAIN", False, None, "sequence or previous hash does not match")
    if key_record is None:
        return Verification("UNKNOWN_KEY", False, None, "public key is not in the verifier's trusted registry")
    if envelope.source_id != key_record.source_id or envelope.key_id != key_record.key_id:
        return Verification("KEY_IDENTITY_MISMATCH", False, None, "envelope identity does not match key registry")
    if issued < _day(key_record.active_from):
        return Verification("KEY_NOT_YET_ACTIVE", False, None, "key was not active when evidence was issued")

    try:
        signature = base64.b64decode(envelope.signature_b64, validate=True)
        if len(signature) != 64:
            raise ValueError("Ed25519 signatures must be 64 bytes")
        Ed25519PublicKey.from_public_bytes(key_record.public_key).verify(
            signature, _canonical(envelope.unsigned_dict()).encode("utf-8")
        )
    except (InvalidSignature, ValueError, TypeError):
        return Verification("INVALID_SIGNATURE", False, None, "Ed25519 signature verification failed")

    evidence_hash = envelope.envelope_hash()
    trust_endings = [
        (_day(key_record.revoked_at), "revocation")
        for _ in [0] if key_record.revoked_at is not None
    ] + [
        (_day(key_record.compromised_from), "compromise")
        for _ in [0] if key_record.compromised_from is not None
    ]
    earliest_ending = min(trust_endings, default=None, key=lambda item: item[0])
    if earliest_ending is not None:
        ending_date, ending_kind = earliest_ending
        simultaneous_endings = {
            kind for day, kind in trust_endings if day == ending_date
        }
        if issued >= ending_date:
            if len(simultaneous_endings) > 1:
                return Verification(
                    "KEY_TRUST_TERMINATED", False, None,
                    "evidence was issued on/after simultaneous key revocation and compromise",
                )
            status = "KEY_REVOKED" if ending_kind == "revocation" else "KEY_COMPROMISED"
            reason = (
                "evidence was issued on/after the earliest recorded key revocation"
                if ending_kind == "revocation"
                else "evidence was issued on/after the earliest recorded key compromise"
            )
            return Verification(status, False, None, reason)
        if now >= ending_date:
            if len(simultaneous_endings) > 1:
                return Verification(
                    "VALID_PRE_TRUST_TERMINATION", False, evidence_hash,
                    "signature is historically valid; current trust is withheld after simultaneous revocation and compromise",
                )
            status = "VALID_PRE_REVOCATION" if ending_kind == "revocation" else "VALID_PRE_COMPROMISE"
            reason = (
                "signature is historically valid; current trust is withheld after revocation"
                if ending_kind == "revocation"
                else "signature is historically valid; current trust is withheld after compromise"
            )
            return Verification(status, False, evidence_hash, reason)
    return Verification("VALID", True, evidence_hash, "Ed25519 signature and envelope metadata verified")


def verify_chain(
    envelopes: list[EvidenceEnvelope],
    key_registry: dict[str, PublicKeyRecord],
    as_of: str,
    trusted_anchor: ChainAnchor | None = None,
) -> ChainVerification:
    results: list[Verification] = []
    previous_hash: str | None = None
    source_id: str | None = None
    for index, envelope in enumerate(envelopes, start=1):
        if source_id is None:
            source_id = envelope.source_id
        if envelope.source_id != source_id:
            results.append(Verification("INVALID_CHAIN", False, None,
                                        "a per-source chain cannot mix source identities"))
            break
        result = verify_envelope(
            envelope, key_registry.get(envelope.key_id), as_of,
            expected_sequence=index, expected_previous_hash=previous_hash,
        )
        results.append(result)
        if result.evidence_hash is None:
            break
        previous_hash = result.evidence_hash

    if trusted_anchor is None:
        anchor_status, anchor_reason = "NOT_CHECKED", "no external trusted checkpoint was supplied"
    elif not envelopes or len(results) != len(envelopes) or previous_hash is None:
        anchor_status, anchor_reason = "ANCHOR_UNVERIFIABLE", "the full chain did not verify"
    else:
        final = envelopes[-1]
        matches = (
            trusted_anchor.source_id == final.source_id
            and trusted_anchor.sequence == final.sequence
            and trusted_anchor.envelope_hash == previous_hash
        )
        anchor_status = "ANCHOR_MATCH" if matches else "ANCHOR_MISMATCH"
        anchor_reason = (
            "verified chain head matches the externally retained checkpoint"
            if matches else "chain head differs from the externally retained checkpoint"
        )
    return ChainVerification(tuple(results), anchor_status, anchor_reason)
