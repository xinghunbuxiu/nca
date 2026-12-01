"""Finite trust root for anchoring witness-attestation logs.

The operator pins one offline root public key out of band. That finite root
signs witness-log heads and may authorize a successor root key. Root-log
copies are retained independently by the operator; no higher witness tier is
required. This module does not provide secure key custody or consensus.
"""
from __future__ import annotations

import base64
from dataclasses import dataclass
from typing import Iterable

from nca.signatures import (
    EvidenceEnvelope, PublicKeyRecord, create_envelope, verify_chain,
)

ROOT_ANCHOR_TYPE = "NCA_TRUST_ROOT_WITNESS_ANCHOR_V1"
ROOT_ROTATION_TYPE = "NCA_TRUST_ROOT_KEY_ROTATION_V1"
_ANCHOR_KEYS = {
    "statement_type", "root_source_id", "witness_source_id",
    "witness_log_sequence", "witness_log_head_hash",
}
_ROTATION_KEYS = {
    "statement_type", "root_source_id", "old_key_id", "new_key_id",
    "new_public_key_b64", "generation",
}


@dataclass(frozen=True)
class RetainedRootHead:
    """A root-log head hash copied outside the root-log storage domain."""
    sequence: int
    envelope_hash: str


@dataclass(frozen=True)
class TrustRootReport:
    root_log_status: str
    witness_log_status: str
    root_log_sequence: int
    anchored_witness_sequence: int | None
    presented_witness_sequence: int
    retained_copy_count: int
    root_head_matches_retained_copy: bool
    rollback_proven: bool
    independence_proven: bool
    findings: tuple[str, ...]
    reason: str


def create_witness_log_anchor(
    private_key, root_source_id: str, root_key_id: str,
    root_sequence: int, issued_at: str, witness_log: Iterable[EvidenceEnvelope],
    previous_root_hash: str | None = None,
) -> EvidenceEnvelope:
    """Create a root-signed statement binding the exact witness-log head."""
    entries = list(witness_log)
    if not entries:
        raise ValueError("cannot anchor an empty witness log")
    head = entries[-1]
    if any(item.source_id != head.source_id for item in entries):
        raise ValueError("witness log must contain one source")
    payload = {
        "statement_type": ROOT_ANCHOR_TYPE,
        "root_source_id": root_source_id,
        "witness_source_id": head.source_id,
        "witness_log_sequence": head.sequence,
        "witness_log_head_hash": head.envelope_hash(),
    }
    return create_envelope(
        private_key, root_source_id, root_key_id, root_sequence,
        issued_at, payload, previous_root_hash,
    )


def create_root_key_rotation(
    private_key, root_source_id: str, active_key_id: str,
    root_sequence: int, issued_at: str, new_key_id: str,
    new_public_key: bytes, generation: int,
    previous_root_hash: str,
) -> EvidenceEnvelope:
    """Authorize a successor key; the old active key signs the transition."""
    if not new_key_id or len(new_public_key) != 32 or generation < 2:
        raise ValueError("rotation requires a new key, raw Ed25519 public key, and generation >= 2")
    payload = {
        "statement_type": ROOT_ROTATION_TYPE,
        "root_source_id": root_source_id,
        "old_key_id": active_key_id,
        "new_key_id": new_key_id,
        "new_public_key_b64": base64.b64encode(new_public_key).decode("ascii"),
        "generation": generation,
    }
    return create_envelope(
        private_key, root_source_id, active_key_id, root_sequence,
        issued_at, payload, previous_root_hash,
    )


def verify_root_anchored_witness_log(
    root_log: Iterable[EvidenceEnvelope],
    witness_log: Iterable[EvidenceEnvelope],
    key_registry: dict[str, PublicKeyRecord],
    pinned_root_key_id: str,
    as_of: str,
    retained_root_heads: Iterable[RetainedRootHead] = (),
) -> TrustRootReport:
    """Verify the finite root chain and compare a witness log with its root anchor.

    The initial root key is a trust input pinned out of band. Root-log copies
    are optional evidence for latestness; without one, signatures can be valid
    while rollback/truncation of the root log remains undetectable.
    """
    roots, witnesses = list(root_log), list(witness_log)
    copies = list(retained_root_heads)
    def report(root_status, witness_status, anchor_seq=None, latest=False,
               findings=(), reason=""):
        return TrustRootReport(
            root_status, witness_status, len(roots), anchor_seq,
            witnesses[-1].sequence if witnesses else 0, len(copies),
            latest, False, False, tuple(findings), reason,
        )

    if not roots:
        return report("NO_ROOT_LOG", "NOT_CHECKED", reason="no root-signed log supplied")
    root_id = roots[0].source_id
    pinned = key_registry.get(pinned_root_key_id)
    if pinned is None or pinned.source_id != root_id or roots[0].key_id != pinned_root_key_id:
        return report("UNTRUSTED_PINNED_ROOT", "NOT_CHECKED",
                      reason="pinned root key is absent or belongs to another root identity")
    chain = verify_chain(roots, key_registry, as_of)
    if len(chain.results) != len(roots) or any(x.evidence_hash is None for x in chain.results):
        return report("INVALID_ROOT_LOG", "NOT_CHECKED",
                      reason="root signature, sequence, or hash-link verification failed")

    active_key_id = pinned_root_key_id
    latest_anchors: dict[str, tuple[int, str]] = {}
    generation = 1
    findings = []
    for item in roots:
        if item.source_id != root_id or item.key_id != active_key_id:
            return report("INVALID_ROOT_KEY_TRANSITION", "NOT_CHECKED",
                          findings=findings,
                          reason="root statement was not signed by the currently authorized root key")
        try:
            payload = item.payload()
            if not isinstance(payload, dict):
                raise ValueError("root statement payload must be an object")
            kind = payload.get("statement_type")
            if kind == ROOT_ANCHOR_TYPE:
                if set(payload) != _ANCHOR_KEYS or payload.get("root_source_id") != root_id:
                    raise ValueError("root anchor fields or identity are invalid")
                witness_id = payload["witness_source_id"]
                seq, digest = payload["witness_log_sequence"], payload["witness_log_head_hash"]
                if (not isinstance(witness_id, str) or not witness_id.strip()
                    or not isinstance(seq, int) or isinstance(seq, bool) or seq < 1
                    or not isinstance(digest, str) or len(digest) != 64):
                    raise ValueError("witness identity, anchor sequence, or hash is invalid")
                previous_anchor = latest_anchors.get(witness_id)
                if previous_anchor and seq < previous_anchor[0]:
                    raise ValueError("root log contains a regressing witness anchor")
                if previous_anchor and seq == previous_anchor[0] and digest != previous_anchor[1]:
                    raise ValueError("root log contains conflicting witness anchors at one sequence")
                latest_anchors[witness_id] = (seq, digest)
            elif kind == ROOT_ROTATION_TYPE:
                if set(payload) != _ROTATION_KEYS or payload.get("root_source_id") != root_id:
                    raise ValueError("root rotation fields or identity are invalid")
                if payload.get("old_key_id") != active_key_id:
                    raise ValueError("rotation does not name the active old key")
                new_id = payload["new_key_id"]
                new_record = key_registry.get(new_id)
                new_bytes = base64.b64decode(payload["new_public_key_b64"], validate=True)
                if (new_record is None or new_record.source_id != root_id
                    or new_record.public_key != new_bytes or len(new_bytes) != 32):
                    raise ValueError("rotated public key is not present in the trusted key registry")
                if payload.get("generation") != generation + 1:
                    raise ValueError("root key generation is not consecutive")
                generation += 1
                active_key_id = new_id
            else:
                raise ValueError("unknown root statement type")
        except (KeyError, TypeError, ValueError) as exc:
            return report("INVALID_ROOT_STATEMENT", "NOT_CHECKED",
                          findings=findings, reason=str(exc))

    root_status = "ROOT_KEY_PINNED_NO_EXTERNAL_COPY"
    latestness = False
    if copies:
        by_sequence = {}
        for copy in copies:
            if (not isinstance(copy.sequence, int) or isinstance(copy.sequence, bool)
                or copy.sequence < 1 or not isinstance(copy.envelope_hash, str)
                or len(copy.envelope_hash) != 64):
                return report("INVALID_RETAINED_ROOT_COPY", "NOT_CHECKED",
                              findings=findings, reason="retained root head copy is malformed")
            by_sequence.setdefault(copy.sequence, set()).add(copy.envelope_hash)
        conflicts = [seq for seq, hashes in by_sequence.items() if len(hashes) > 1]
        if conflicts:
            return report("ROOT_LOG_HEAD_CONFLICT", "NOT_CHECKED",
                          findings=[f"CONFLICTING_RETAINED_ROOT_HEAD:{x}" for x in conflicts],
                          reason="independently retained copies disagree at the same root-log sequence")
        retained_seq = max(by_sequence)
        retained_hash = next(iter(by_sequence[retained_seq]))
        mismatch = any(
            copy.sequence <= len(roots)
            and roots[copy.sequence - 1].envelope_hash() != copy.envelope_hash
            for copy in copies
        )
        if mismatch:
            root_status = "ROOT_LOG_HEAD_CONFLICT"
        elif len(roots) < retained_seq:
            root_status = "ROOT_LOG_BEHIND_RETAINED_COPY"
        elif len(roots) > retained_seq:
            root_status = "ROOT_LOG_TAIL_UNANCHORED"
        else:
            root_status = "ROOT_LOG_HEAD_MATCHES_RETAINED_COPY"
            latestness = True

    if not witnesses:
        return report(root_status, "EMPTY_WITNESS_LOG",
                      latest=latestness, findings=findings,
                      reason="root chain verified; witness log is empty")
    witness_chain = verify_chain(witnesses, {
        key_id: record for key_id, record in key_registry.items()
        if record.source_id == witnesses[0].source_id
    }, as_of)
    if (len(witness_chain.results) != len(witnesses)
        or any(x.evidence_hash is None for x in witness_chain.results)):
        return report(root_status, "INVALID_WITNESS_LOG",
                      anchor_seq=latest_anchor[1] if latest_anchor else None,
                      latest=latestness, findings=findings,
                      reason="witness signature, sequence, or hash-link verification failed")
    latest_anchor = latest_anchors.get(witnesses[0].source_id)
    if latest_anchor is None:
        return report(root_status, "NO_WITNESS_ROOT_ANCHOR",
                      latest=latestness, findings=findings,
                      reason="no root statement anchors this witness identity")
    anchored_seq, anchored_hash = latest_anchor
    presented_seq = witnesses[-1].sequence
    if presented_seq < anchored_seq:
        status = "WITNESS_LOG_BEHIND_ROOT_ANCHOR"
    elif presented_seq == anchored_seq and witnesses[-1].envelope_hash() != anchored_hash:
        status = "WITNESS_LOG_ANCHOR_MISMATCH"
    elif presented_seq == anchored_seq:
        status = "WITNESS_LOG_ANCHORED"
    else:
        status = "WITNESS_LOG_UNANCHORED_TAIL"
    if root_status in {"ROOT_LOG_BEHIND_RETAINED_COPY", "ROOT_LOG_HEAD_CONFLICT"}:
        findings.append(root_status)
    elif root_status == "ROOT_LOG_TAIL_UNANCHORED":
        findings.append("ROOT_LOG_HAS_UNANCHORED_TAIL")
    return report(
        root_status, status, anchored_seq, latestness, findings,
        "root signatures and witness chain verified; root-copy equality and witness-head status are reported separately",
    )
