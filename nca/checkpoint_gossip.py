"""Cross-node exchange of signed ledger checkpoints.

Receipts authenticate a node's declaration that it retained a specific signed
checkpoint. They do not prove physical retention, peer honesty, real-world
identity, source independence, or distributed consensus.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

from nca.ledger import CHECKPOINT_TYPE
from nca.signatures import (
    EvidenceEnvelope, PublicKeyRecord, create_envelope, verify_chain, verify_envelope,
)

RECEIPT_TYPE = "NCA_CHECKPOINT_RECEIPT_V1"
_RECEIPT_KEYS = {
    "receipt_type", "retainer_source_id", "checkpoint_envelope",
    "checkpoint_envelope_hash", "ledger_id", "ledger_source_id",
    "ledger_sequence", "ledger_head_hash",
}
_CHECKPOINT_KEYS = {
    "checkpoint_type", "ledger_id", "ledger_source_id",
    "ledger_sequence", "ledger_head_hash",
}


class GossipError(ValueError):
    """Invalid checkpoint receipt input."""


@dataclass(frozen=True)
class GossipReport:
    status: str
    ledger_ids: tuple[str, ...]
    receipt_count: int
    participating_retainers: tuple[str, ...]
    missing_retainers: tuple[str, ...]
    findings: tuple[str, ...]
    rollback_proven: bool
    independence_proven: bool
    reason: str


def _checkpoint_fields(checkpoint: EvidenceEnvelope) -> dict:
    try:
        payload = checkpoint.payload()
    except (TypeError, ValueError) as exc:
        raise GossipError("checkpoint payload is not valid JSON") from exc
    if not isinstance(payload, dict) or set(payload) != _CHECKPOINT_KEYS:
        raise GossipError("checkpoint payload fields do not match schema")
    if payload.get("checkpoint_type") != CHECKPOINT_TYPE:
        raise GossipError("unsupported checkpoint type")
    if (not isinstance(payload["ledger_id"], str) or not payload["ledger_id"]
        or not isinstance(payload["ledger_source_id"], str) or not payload["ledger_source_id"]
        or not isinstance(payload["ledger_sequence"], int)
        or isinstance(payload["ledger_sequence"], bool) or payload["ledger_sequence"] < 1
        or not isinstance(payload["ledger_head_hash"], str) or not payload["ledger_head_hash"]):
        raise GossipError("checkpoint identity or head fields are invalid")
    return payload


def create_checkpoint_receipt(
    private_key, retainer_source_id: str, retainer_key_id: str,
    receipt_sequence: int, issued_at: str, checkpoint: EvidenceEnvelope,
    previous_receipt_hash: str | None = None,
) -> EvidenceEnvelope:
    """Sign a receipt binding the complete checkpoint envelope and its hash."""
    if not retainer_source_id or not retainer_key_id:
        raise ValueError("retainer source and key IDs are required")
    fields = _checkpoint_fields(checkpoint)
    payload = {
        "receipt_type": RECEIPT_TYPE,
        "retainer_source_id": retainer_source_id,
        "checkpoint_envelope": checkpoint.to_dict(),
        "checkpoint_envelope_hash": checkpoint.envelope_hash(),
        "ledger_id": fields["ledger_id"],
        "ledger_source_id": fields["ledger_source_id"],
        "ledger_sequence": fields["ledger_sequence"],
        "ledger_head_hash": fields["ledger_head_hash"],
    }
    return create_envelope(
        private_key, retainer_source_id, retainer_key_id, receipt_sequence,
        issued_at, payload, previous_receipt_hash,
    )


def _envelope_from_payload(value) -> EvidenceEnvelope:
    expected = {
        "schema_version", "source_id", "key_id", "sequence", "issued_at",
        "payload_json", "payload_sha256", "previous_hash", "signature_b64",
    }
    if not isinstance(value, dict) or set(value) != expected:
        raise GossipError("embedded checkpoint envelope fields do not match schema")
    try:
        return EvidenceEnvelope(**value)
    except (TypeError, ValueError) as exc:
        raise GossipError("embedded checkpoint envelope is malformed") from exc


def verify_checkpoint_gossip(
    receipts_by_retainer: Mapping[str, Iterable[EvidenceEnvelope]],
    key_registry: dict[str, PublicKeyRecord],
    as_of: str,
    expected_retainers: Iterable[str] = (),
) -> GossipReport:
    """Compare signed retained-checkpoint views without claiming consensus.

    Same-sequence/different-head observations are equivocation evidence.
    A lower latest sequence is only STALE_OR_BEHIND: an offline or delayed peer
    is indistinguishable from a peer presenting a rolled-back view.
    """
    expected = set(expected_retainers)
    supplied = set(receipts_by_retainer)
    missing = tuple(sorted(expected - supplied))
    unexpected = tuple(sorted(supplied - expected)) if expected else ()
    valid_views: dict[str, dict[str, list[tuple[int, str]]]] = {}
    count = 0
    findings: list[str] = []

    for retainer in sorted(supplied):
        items = list(receipts_by_retainer[retainer])
        count += len(items)
        if not items:
            continue
        chain = verify_chain(items, key_registry, as_of)
        if len(chain.results) != len(items) or any(r.evidence_hash is None for r in chain.results):
            return GossipReport(
                "INVALID_RECEIPT_CHAIN", (), count, tuple(sorted(supplied)),
                missing, tuple(findings), False, False,
                f"receipt chain for {retainer} failed signature, sequence, or hash-link validation",
            )
        per_ledger: dict[str, list[tuple[int, str]]] = {}
        last_sequence: dict[str, int] = {}
        for receipt in items:
            if receipt.source_id != retainer:
                return GossipReport("INVALID_RECEIPT", (), count, tuple(sorted(supplied)),
                    missing, tuple(findings), False, False, "receipt signer does not match retainer")
            try:
                payload = receipt.payload()
                if not isinstance(payload, dict) or set(payload) != _RECEIPT_KEYS:
                    raise GossipError("receipt payload fields do not match schema")
                if payload["receipt_type"] != RECEIPT_TYPE or payload["retainer_source_id"] != retainer:
                    raise GossipError("receipt type or retainer identity mismatch")
                checkpoint = _envelope_from_payload(payload["checkpoint_envelope"])
                if checkpoint.envelope_hash() != payload["checkpoint_envelope_hash"]:
                    raise GossipError("embedded checkpoint hash mismatch")
                verified = verify_envelope(
                    checkpoint, key_registry.get(checkpoint.key_id), as_of,
                    checkpoint.sequence, checkpoint.previous_hash,
                )
                if not verified.trusted_now:
                    raise GossipError("embedded checkpoint signature is not trusted: " + verified.status)
                fields = _checkpoint_fields(checkpoint)
                for key in ("ledger_id", "ledger_source_id", "ledger_sequence", "ledger_head_hash"):
                    if payload.get(key) != fields[key]:
                        raise GossipError("receipt fields do not match embedded checkpoint")
            except (GossipError, TypeError, ValueError, KeyError) as exc:
                return GossipReport("INVALID_RECEIPT", (), count, tuple(sorted(supplied)),
                    missing, tuple(findings), False, False, str(exc))
            ledger_id = fields["ledger_id"]
            sequence = fields["ledger_sequence"]
            head = fields["ledger_head_hash"]
            if sequence < last_sequence.get(ledger_id, 0):
                findings.append(f"RECEIPT_VIEW_REGRESSION:{retainer}:{ledger_id}:{sequence}")
            last_sequence[ledger_id] = max(sequence, last_sequence.get(ledger_id, 0))
            per_ledger.setdefault(ledger_id, []).append((sequence, head))
        valid_views[retainer] = per_ledger

    if unexpected:
        findings.extend(f"UNEXPECTED_RETAINER:{peer}" for peer in sorted(unexpected))
    regressions = [x for x in findings if x.startswith("RECEIPT_VIEW_REGRESSION:")]
    if regressions:
        return GossipReport("RECEIPT_REGRESSION", tuple(sorted({
            ledger for peer_views in valid_views.values() for ledger in peer_views
        })), count, tuple(sorted(supplied)), missing, tuple(findings), False, False,
        "a retainer signed a later receipt sequence with an older checkpoint view")

    ledger_ids = sorted({ledger for views in valid_views.values() for ledger in views})
    latest: dict[str, dict[str, tuple[int, str]]] = {}
    for peer, views in valid_views.items():
        for ledger, history in views.items():
            latest.setdefault(ledger, {})[peer] = max(history, key=lambda item: item[0])

    equivocations = []
    stale = []
    for ledger, peer_views in latest.items():
        by_sequence: dict[int, set[str]] = {}
        for sequence, head in peer_views.values():
            by_sequence.setdefault(sequence, set()).add(head)
        for sequence, heads in by_sequence.items():
            if len(heads) > 1:
                equivocations.append(f"EQUIVOCATION:{ledger}:{sequence}")
        highest = max((sequence for sequence, _ in peer_views.values()), default=0)
        for peer, (sequence, _head) in peer_views.items():
            if sequence < highest:
                stale.append(f"STALE_OR_BEHIND:{peer}:{ledger}:{sequence}<{highest}")

    findings.extend(equivocations)
    findings.extend(stale)
    if equivocations:
        status, reason = "EQUIVOCATION", "different signed checkpoint heads were reported for the same ledger sequence"
    elif stale:
        status, reason = "STALE_OR_BEHIND", "at least one retainer reports an older checkpoint; lag and rollback cannot be distinguished"
    elif missing or unexpected:
        status, reason = "INCOMPLETE_PEERS", "the observed retainer set differs from the configured expected set"
    elif not count:
        status, reason = "NO_VIEWS", "no signed checkpoint receipts were supplied"
    else:
        status, reason = "CONSISTENT", "all supplied retainers report matching latest checkpoint sequence and head"
    return GossipReport(
        status, tuple(ledger_ids), count, tuple(sorted(supplied)), missing,
        tuple(findings), False, False, reason,
    )
