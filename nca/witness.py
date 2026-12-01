"""Dual-signed collection-event attestations.

Two signatures authenticate declarations, not physical observation, claim truth,
or independence. Replay checks are scoped to the supplied verification batch.
"""
from dataclasses import dataclass
from datetime import date
from typing import Iterable
from nca.signatures import EvidenceEnvelope, PublicKeyRecord, create_envelope, verify_envelope
from nca.signed_lineage import SignedLineageReport

EVENT_TYPE = "NCA_COLLECTION_EVENT_V1"
EVENT_KEYS = {"event_type", "event_id", "evidence_id", "claim_id", "collector_source_id",
              "witness_source_id", "observed_at", "nonce", "method", "signer_role"}

@dataclass(frozen=True)
class CollectionEvent:
    event_id: str
    evidence_id: str
    claim_id: str
    collector_source_id: str
    witness_source_id: str
    observed_at: str
    nonce: str
    method: str

    def __post_init__(self):
        for name in ("event_id", "evidence_id", "claim_id", "collector_source_id",
                     "witness_source_id", "nonce", "method"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        try:
            date.fromisoformat(self.observed_at)
        except (TypeError, ValueError) as exc:
            raise ValueError("observed_at must be ISO YYYY-MM-DD") from exc
        if self.collector_source_id == self.witness_source_id:
            raise ValueError("collector and witness must differ")

@dataclass(frozen=True)
class WitnessReport:
    status: str
    event_ids: tuple[str, ...]
    signature_statuses: tuple[str, ...]
    witnessed_event_count: int
    observations_proven: bool
    claim_truth_proven: bool
    independence_proven: bool
    reason: str

def _payload(event, role):
    if role not in {"COLLECTOR", "WITNESS"}:
        raise ValueError("role must be COLLECTOR or WITNESS")
    return {"event_type": EVENT_TYPE, "event_id": event.event_id,
            "evidence_id": event.evidence_id, "claim_id": event.claim_id,
            "collector_source_id": event.collector_source_id,
            "witness_source_id": event.witness_source_id,
            "observed_at": event.observed_at, "nonce": event.nonce,
            "method": event.method, "signer_role": role}

def sign_collection_event(private_key, key_id, event, role, issued_at):
    source = event.collector_source_id if role == "COLLECTOR" else (
        event.witness_source_id if role == "WITNESS" else None)
    if source is None:
        raise ValueError("role must be COLLECTOR or WITNESS")
    return create_envelope(private_key, source, key_id, 1, issued_at, _payload(event, role))

def verify_collection_events(envelopes: Iterable[EvidenceEnvelope],
                              key_registry: dict[str, PublicKeyRecord], as_of: str,
                              signed_lineage: SignedLineageReport) -> WitnessReport:
    items = list(envelopes)
    if signed_lineage.status != "VALID_DECLARATIONS":
        return WitnessReport("INVALID_SIGNED_LINEAGE", (), (), 0, False, False, False,
                             "valid signed lineage is required")
    records = {r.evidence_id: r for r in signed_lineage.records}
    if not items:
        return WitnessReport("NO_WITNESS_EVENTS", (), (), 0, False, False, False,
                             "no event signatures supplied")
    grouped, statuses = {}, []
    for envelope in items:
        result = verify_envelope(envelope, key_registry.get(envelope.key_id), as_of, 1, None)
        statuses.append(result.status)
        if not result.trusted_now:
            return WitnessReport("UNTRUSTED_EVENT_SIGNATURE", (), tuple(statuses), 0,
                                 False, False, False, result.reason)
        try:
            p = envelope.payload()
        except (ValueError, TypeError):
            return WitnessReport("INVALID_EVENT_PAYLOAD", (), tuple(statuses), 0,
                                 False, False, False, "payload is invalid JSON")
        if not isinstance(p, dict) or set(p) != EVENT_KEYS:
            return WitnessReport("INVALID_EVENT_PAYLOAD", (), tuple(statuses), 0,
                                 False, False, False, "payload fields do not match schema")
        if p["event_type"] != EVENT_TYPE or not all(
            isinstance(p[k], str) and p[k].strip() for k in EVENT_KEYS
        ):
            return WitnessReport("INVALID_EVENT_PAYLOAD", (), tuple(statuses), 0,
                                 False, False, False, "invalid event field")
        role = p["signer_role"]
        expected = p["collector_source_id"] if role == "COLLECTOR" else (
            p["witness_source_id"] if role == "WITNESS" else None)
        if expected is None or envelope.source_id != expected:
            return WitnessReport("SIGNER_ROLE_MISMATCH", (), tuple(statuses), 0,
                                 False, False, False, "signer does not match declared role")
        try:
            date.fromisoformat(p["observed_at"])
        except ValueError:
            return WitnessReport("INVALID_EVENT_PAYLOAD", (), tuple(statuses), 0,
                                 False, False, False, "observed_at is not an ISO date")
        grouped.setdefault(p["event_id"], []).append(p)
    if len(items) % 2:
        return WitnessReport("INCOMPLETE_WITNESS_PAIR", tuple(grouped), tuple(statuses), 0,
                             False, False, False, "each event needs exactly two signatures")
    seen_nonces, witnessed = set(), []
    for event_id, pair in grouped.items():
        if len(pair) > 2:
            return WitnessReport("REPLAY_DETECTED", tuple(witnessed), tuple(statuses), 0,
                                 False, False, False, "event_id was repeated in this batch")
        if len(pair) != 2:
            return WitnessReport("DUPLICATE_OR_MISSING_ROLE", tuple(witnessed), tuple(statuses), 0,
                                 False, False, False, "exactly two signatures required")
        core = [{k:v for k,v in p.items() if k != "signer_role"} for p in pair]
        if core[0] != core[1]:
            return WitnessReport("EVENT_STATEMENT_MISMATCH", tuple(witnessed), tuple(statuses), 0,
                                 False, False, False, "signers signed different event data")
        if {p["signer_role"] for p in pair} != {"COLLECTOR", "WITNESS"}:
            return WitnessReport("DUPLICATE_OR_MISSING_ROLE", tuple(witnessed), tuple(statuses), 0,
                                 False, False, False, "one collector and one witness required")
        p = pair[0]
        if p["collector_source_id"] == p["witness_source_id"]:
            return WitnessReport("SELF_WITNESS_REJECTED", tuple(witnessed), tuple(statuses), 0,
                                 False, False, False, "self-witness is not accepted")
        if p["nonce"] in seen_nonces:
            return WitnessReport("REPLAY_DETECTED", tuple(witnessed), tuple(statuses), 0,
                                 False, False, False, "nonce reused in this batch")
        seen_nonces.add(p["nonce"])
        record = records.get(p["evidence_id"])
        if (record is None or record.kind != "OBSERVATION"
                or record.source_id != p["collector_source_id"]
                or record.claim_id != p["claim_id"]):
            return WitnessReport("EVIDENCE_BINDING_MISMATCH", tuple(witnessed), tuple(statuses), 0,
                                 False, False, False, "event does not match a signed OBSERVATION")
        witnessed.append(event_id)
    return WitnessReport("WITNESSED_COLLECTION_EVENTS", tuple(witnessed), tuple(statuses),
                         len(witnessed), False, False, False,
                         "two keys signed one event declaration; observation, truth, and independence unproven")
