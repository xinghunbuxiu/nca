"""Independent peer attestations of retainer receipt-log heads.

A witness attests to a signed receipt envelope it observed. A later verifier
can compare the retainer's presented receipt chain with that previously
attested head. This detects a stale presentation relative to retained evidence;
it does not prove physical rollback or consensus.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

from nca.checkpoint_gossip import (
    RECEIPT_TYPE, GossipError, _envelope_from_payload, verify_checkpoint_gossip,
)
from nca.signatures import (
    EvidenceEnvelope, PublicKeyRecord, create_envelope, verify_chain, verify_envelope,
)

HEAD_ATTESTATION_TYPE = "NCA_RETAINER_HEAD_ATTESTATION_V1"
_ATTESTATION_KEYS = {
    "attestation_type", "witness_source_id", "retainer_source_id",
    "receipt_envelope", "receipt_envelope_hash", "receipt_sequence",
    "ledger_id", "ledger_source_id", "checkpoint_sequence", "checkpoint_head_hash",
}
_RECEIPT_KEYS = {
    "receipt_type", "retainer_source_id", "checkpoint_envelope",
    "checkpoint_envelope_hash", "ledger_id", "ledger_source_id",
    "ledger_sequence", "ledger_head_hash",
}


@dataclass(frozen=True)
class ReceiptHeadReport:
    status: str
    retainer_source_id: str
    ledger_id: str | None
    presented_receipt_sequence: int | None
    presented_receipt_hash: str | None
    highest_attested_sequence: int | None
    witness_count: int
    missing_witnesses: tuple[str, ...]
    findings: tuple[str, ...]
    rollback_proven: bool
    independence_proven: bool
    reason: str


def _receipt_fields(receipt: EvidenceEnvelope) -> dict:
    try:
        payload = receipt.payload()
    except (TypeError, ValueError) as exc:
        raise GossipError("receipt payload is not valid JSON") from exc
    if not isinstance(payload, dict) or set(payload) != _RECEIPT_KEYS:
        raise GossipError("receipt payload fields do not match schema")
    if payload.get("receipt_type") != RECEIPT_TYPE:
        raise GossipError("unsupported receipt type")
    if payload.get("retainer_source_id") != receipt.source_id:
        raise GossipError("receipt signer and retainer identity mismatch")
    return payload


def create_retainer_head_attestation(
    private_key,
    witness_source_id: str,
    witness_key_id: str,
    attestation_sequence: int,
    issued_at: str,
    receipt_head: EvidenceEnvelope,
    previous_attestation_hash: str | None = None,
) -> EvidenceEnvelope:
    """Sign an observer's statement that it retained this exact receipt head."""
    if not witness_source_id or not witness_key_id:
        raise ValueError("witness source and key IDs are required")
    fields = _receipt_fields(receipt_head)
    checkpoint = _envelope_from_payload(fields["checkpoint_envelope"])
    cp = checkpoint.payload()
    payload = {
        "attestation_type": HEAD_ATTESTATION_TYPE,
        "witness_source_id": witness_source_id,
        "retainer_source_id": receipt_head.source_id,
        "receipt_envelope": receipt_head.to_dict(),
        "receipt_envelope_hash": receipt_head.envelope_hash(),
        "receipt_sequence": receipt_head.sequence,
        "ledger_id": fields["ledger_id"],
        "ledger_source_id": fields["ledger_source_id"],
        "checkpoint_sequence": cp["ledger_sequence"],
        "checkpoint_head_hash": cp["ledger_head_hash"],
    }
    return create_envelope(
        private_key, witness_source_id, witness_key_id, attestation_sequence,
        issued_at, payload, previous_attestation_hash,
    )


def _invalid(retainer: str, status: str, reason: str, witness_count: int = 0,
             missing: tuple[str, ...] = (), findings: tuple[str, ...] = ()) -> ReceiptHeadReport:
    return ReceiptHeadReport(
        status, retainer, None, None, None, None, witness_count, missing,
        findings, False, False, reason,
    )


def verify_retainer_receipt_head(
    retainer_receipts: Iterable[EvidenceEnvelope],
    attestations_by_witness: Mapping[str, Iterable[EvidenceEnvelope]],
    key_registry: dict[str, PublicKeyRecord],
    as_of: str,
    expected_witnesses: Iterable[str] = (),
) -> ReceiptHeadReport:
    """Compare a presented valid retainer chain with independently retained heads.

    A lower presented sequence than an attested sequence is reported as
    BEHIND_PREVIOUSLY_ATTESTED_HEAD. It may be a stale prefix or rollback;
    these causes are not distinguishable from signatures alone.
    """
    receipts = list(retainer_receipts)
    if not receipts:
        return _invalid("", "NO_RECEIPT_CHAIN", "retainer supplied no receipt chain")
    retainer = receipts[0].source_id
    current_report = verify_checkpoint_gossip(
        {retainer: receipts}, key_registry, as_of, {retainer},
    )
    if current_report.status in {
        "INVALID_RECEIPT_CHAIN", "INVALID_RECEIPT", "RECEIPT_REGRESSION",
    }:
        return _invalid(
            retainer, "INVALID_RETAINER_CHAIN",
            current_report.reason, len(attestations_by_witness),
        )
    current = receipts[-1]
    try:
        current_fields = _receipt_fields(current)
    except GossipError as exc:
        return _invalid(retainer, "INVALID_RECEIPT_CHAIN", str(exc))
    ledger_id = current_fields["ledger_id"]
    current_hash = current.envelope_hash()
    current_sequence = current.sequence

    expected = set(expected_witnesses)
    supplied = set(attestations_by_witness)
    missing = tuple(sorted(expected - supplied))
    findings: list[str] = []
    observations: list[tuple[str, int, str]] = []
    per_witness_latest: dict[str, int] = {}

    for witness in sorted(supplied):
        chain_items = list(attestations_by_witness[witness])
        if not chain_items:
            continue
        chain = verify_chain(chain_items, key_registry, as_of)
        if (len(chain.results) != len(chain_items)
            or any(result.evidence_hash is None for result in chain.results)):
            return _invalid(
                retainer, "INVALID_WITNESS_CHAIN",
                f"witness chain for {witness} failed signature, sequence, or hash-link validation",
                len(supplied), missing, tuple(findings),
            )
        previous_target_sequence = 0
        for attestation in chain_items:
            if attestation.source_id != witness:
                return _invalid(retainer, "INVALID_WITNESS_ATTESTATION",
                    "attestation signer does not match witness", len(supplied), missing, tuple(findings))
            try:
                payload = attestation.payload()
                if not isinstance(payload, dict) or set(payload) != _ATTESTATION_KEYS:
                    raise GossipError("attestation payload fields do not match schema")
                if (payload["attestation_type"] != HEAD_ATTESTATION_TYPE
                    or payload["witness_source_id"] != witness):
                    raise GossipError("attestation type or witness identity mismatch")
                embedded = _envelope_from_payload(payload["receipt_envelope"])
                if embedded.envelope_hash() != payload["receipt_envelope_hash"]:
                    raise GossipError("embedded receipt hash mismatch")
                if (embedded.source_id != payload["retainer_source_id"]
                    or embedded.sequence != payload["receipt_sequence"]):
                    raise GossipError("embedded receipt identity or sequence mismatch")
                signed = verify_envelope(
                    embedded, key_registry.get(embedded.key_id), as_of,
                    embedded.sequence, embedded.previous_hash,
                )
                if not signed.trusted_now:
                    raise GossipError("embedded receipt signature is not trusted: " + signed.status)
                fields = _receipt_fields(embedded)
                checkpoint = _envelope_from_payload(fields["checkpoint_envelope"])
                checkpoint_verification = verify_envelope(
                    checkpoint, key_registry.get(checkpoint.key_id), as_of,
                    checkpoint.sequence, checkpoint.previous_hash,
                )
                if not checkpoint_verification.trusted_now:
                    raise GossipError("embedded checkpoint signature is not trusted: " + checkpoint_verification.status)
                cp = checkpoint.payload()
                if (not isinstance(cp, dict)
                    or set(cp) != {"checkpoint_type", "ledger_id", "ledger_source_id", "ledger_sequence", "ledger_head_hash"}
                    or cp.get("checkpoint_type") != "NCA_LEDGER_CHECKPOINT_V1"):
                    raise GossipError("embedded checkpoint payload fields or type are invalid")
                if (fields["ledger_id"] != cp["ledger_id"]
                    or fields["ledger_source_id"] != cp["ledger_source_id"]
                    or fields["ledger_sequence"] != cp["ledger_sequence"]
                    or fields["ledger_head_hash"] != cp["ledger_head_hash"]):
                    raise GossipError("receipt fields do not match embedded checkpoint")
                bindings = {
                    "ledger_id": fields["ledger_id"],
                    "ledger_source_id": fields["ledger_source_id"],
                    "checkpoint_sequence": cp["ledger_sequence"],
                    "checkpoint_head_hash": cp["ledger_head_hash"],
                }
                if any(payload.get(k) != v for k, v in bindings.items()):
                    raise GossipError("attestation fields do not match embedded receipt")
                if payload["retainer_source_id"] != retainer or fields["ledger_id"] != ledger_id:
                    continue
                target_sequence = embedded.sequence
                if target_sequence < previous_target_sequence:
                    findings.append(f"WITNESS_VIEW_REGRESSION:{witness}:{target_sequence}")
                previous_target_sequence = max(previous_target_sequence, target_sequence)
                observations.append((witness, target_sequence, embedded.envelope_hash()))
            except (GossipError, TypeError, ValueError, KeyError) as exc:
                return _invalid(
                    retainer, "INVALID_WITNESS_ATTESTATION", str(exc),
                    len(supplied), missing, tuple(findings),
                )
        per_witness_latest[witness] = previous_target_sequence

    if any(x.startswith("WITNESS_VIEW_REGRESSION:") for x in findings):
        return ReceiptHeadReport(
            "WITNESS_VIEW_REGRESSION", retainer, ledger_id, current_sequence,
            current_hash, max((x[1] for x in observations), default=None),
            len(supplied), missing, tuple(findings), False, False,
            "a witness later signed an observation of an older retainer receipt head",
        )

    if not observations:
        return ReceiptHeadReport(
            "NO_EXTERNAL_HEAD_ANCHOR", retainer, ledger_id, current_sequence,
            current_hash, None, len(supplied), missing, tuple(findings), False, False,
            "no valid witness attestation was supplied for this ledger",
        )

    by_sequence: dict[int, set[str]] = {}
    for _witness, sequence, digest in observations:
        by_sequence.setdefault(sequence, set()).add(digest)
    conflicts = [sequence for sequence, hashes in by_sequence.items() if len(hashes) > 1]
    highest = max(by_sequence)
    highest_hashes = by_sequence[highest]
    if conflicts or len(highest_hashes) > 1:
        findings.extend(f"RETAINER_EQUIVOCATION:{sequence}" for sequence in sorted(set(conflicts + [highest] if len(highest_hashes) > 1 else conflicts)))
        return ReceiptHeadReport(
            "RETAINER_EQUIVOCATION", retainer, ledger_id, current_sequence,
            current_hash, highest, len(supplied), missing, tuple(findings), False, False,
            "valid signatures from the retainer bind different receipt envelopes at the same sequence",
        )

    anchored_hash = next(iter(highest_hashes))
    if current_sequence < highest:
        status = "BEHIND_PREVIOUSLY_ATTESTED_HEAD"
        reason = "presented chain is a valid older prefix than a receipt head previously attested by a witness; stale transfer and rollback remain indistinguishable"
        findings.append(f"PRESENTED_BEHIND:{current_sequence}<{highest}")
    elif current_sequence == highest and current_hash != anchored_hash:
        status = "RETAINER_EQUIVOCATION"
        reason = "presented and independently attested receipt heads have the same sequence but different valid signatures"
        findings.append(f"RETAINER_EQUIVOCATION:{current_sequence}")
    elif current_sequence == highest:
        status = "MATCHES_ATTESTED_HEAD"
        reason = "presented receipt chain ends at the exact envelope hash retained by a witness"
    else:
        status = "UNANCHORED_NEW_HEAD"
        reason = "presented chain is newer than all supplied witness attestations and awaits independent retention"
        findings.append(f"NEW_UNANCHORED_HEAD:{current_sequence}>{highest}")

    if missing and status == "MATCHES_ATTESTED_HEAD":
        status = "INCOMPLETE_WITNESSES"
        reason = "the presented head matches an attested head, but configured witnesses are missing"
    return ReceiptHeadReport(
        status, retainer, ledger_id, current_sequence, current_hash, highest,
        len(supplied), missing, tuple(findings), False, False, reason,
    )
