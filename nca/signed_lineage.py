"""Ed25519 attestations for declared evidence-lineage records.

A valid signature authenticates the exact lineage declaration made by a key.
It does not prove that an OBSERVATION happened, source identity is real,
or that two sources are independent.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable
from nca.lineage import EvidenceRecord, LineageError, validate_lineage
from nca.signatures import EvidenceEnvelope, PublicKeyRecord, Verification, create_envelope, verify_envelope

ATTESTATION_TYPE = "NCA_LINEAGE_V1"
_PAYLOAD_KEYS = {"attestation_type", "evidence_id", "source_id", "claim_id", "kind", "parent_ids"}

@dataclass(frozen=True)
class SignedLineageReport:
    status: str
    records: tuple[EvidenceRecord, ...]
    signature_statuses: tuple[str, ...]
    observations_proven: bool
    independence_proven: bool
    reason: str

def _payload(record: EvidenceRecord) -> dict:
    return {"attestation_type": ATTESTATION_TYPE, "evidence_id": record.evidence_id,
            "source_id": record.source_id, "claim_id": record.claim_id,
            "kind": record.kind, "parent_ids": list(record.parent_ids)}

def sign_lineage_record(private_key, key_id: str, record: EvidenceRecord,
                        issued_at: str) -> EvidenceEnvelope:
    """Sign evidence identity, claim, kind, and all declared parent links."""
    if not key_id.strip():
        raise ValueError("key_id is required")
    return create_envelope(private_key, record.source_id, key_id, 1, issued_at, _payload(record))

def verify_signed_lineage(envelopes: Iterable[EvidenceEnvelope],
                           key_registry: dict[str, PublicKeyRecord],
                           as_of: str) -> SignedLineageReport:
    """Verify each signed declaration, then validate their complete lineage graph.

    Each item is an individually signed declaration (sequence 1), not a
    replay-protected source event log. Replay prevention is outside this module.
    """
    items = list(envelopes)
    if not items:
        return SignedLineageReport("NO_ATTESTATIONS", (), (), False, False,
                                   "no signed lineage records supplied")
    records, statuses = [], []
    for envelope in items:
        result: Verification = verify_envelope(
            envelope, key_registry.get(envelope.key_id), as_of, 1, None
        )
        statuses.append(result.status)
        if not result.trusted_now:
            return SignedLineageReport("UNTRUSTED_ATTESTATION", tuple(records),
                tuple(statuses), False, False, "signature/key trust failed: " + result.status)
        try:
            payload = envelope.payload()
        except (ValueError, TypeError):
            return SignedLineageReport("INVALID_ATTESTATION_PAYLOAD", tuple(records),
                tuple(statuses), False, False, "payload is not valid JSON")
        if not isinstance(payload, dict) or set(payload) != _PAYLOAD_KEYS:
            return SignedLineageReport("INVALID_ATTESTATION_PAYLOAD", tuple(records),
                tuple(statuses), False, False, "payload fields do not match schema")
        if payload["attestation_type"] != ATTESTATION_TYPE:
            return SignedLineageReport("INVALID_ATTESTATION_PAYLOAD", tuple(records),
                tuple(statuses), False, False, "unknown attestation type")
        string_fields = ("evidence_id", "source_id", "claim_id", "kind")
        if not all(isinstance(payload[field], str) for field in string_fields):
            return SignedLineageReport("INVALID_ATTESTATION_PAYLOAD", tuple(records),
                tuple(statuses), False, False, "identity and kind fields must be strings")
        if payload["source_id"] != envelope.source_id:
            return SignedLineageReport("SOURCE_BINDING_MISMATCH", tuple(records),
                tuple(statuses), False, False, "signed source differs from envelope signer")
        if not isinstance(payload["parent_ids"], list) or not all(
            isinstance(parent, str) for parent in payload["parent_ids"]
        ):
            return SignedLineageReport("INVALID_ATTESTATION_PAYLOAD", tuple(records),
                tuple(statuses), False, False, "parent_ids must be strings")
        try:
            records.append(EvidenceRecord(payload["evidence_id"], payload["source_id"],
                payload["claim_id"], payload["kind"], tuple(payload["parent_ids"])))
        except (TypeError, ValueError):
            return SignedLineageReport("INVALID_ATTESTATION_PAYLOAD", tuple(records),
                tuple(statuses), False, False, "invalid signed record field types")
    try:
        validate_lineage(records)
    except (LineageError, AttributeError) as exc:
        return SignedLineageReport("INVALID_LINEAGE_GRAPH", tuple(records),
            tuple(statuses), False, False, str(exc))
    return SignedLineageReport("VALID_DECLARATIONS", tuple(records), tuple(statuses),
        False, False,
        "signatures authenticate declarations only; observation and independence remain unproven")
