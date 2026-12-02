"""Append-only evidence lifecycle prototype for explicit correction and retraction.

This module is intentionally isolated from the production cognitive cycle. It keeps
observations immutable, records explicit lifecycle events, and projects active
evidence into the existing bounded inference engine.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from .facts import Fact, FactMemory, parse_sentence
from .inference import InferenceEngine

SCHEMA_VERSION = 1


@dataclass(frozen=True)
class EvidenceRecord:
    evidence_id: str
    fact: Fact
    state: str = "ACTIVE"
    superseded_by: str | None = None
    retraction_reason: str | None = None


class EvidenceLifecycle:
    """Append-only observation history with explicit, auditable corrections."""

    def __init__(self, records=(), events=()):
        self.records: list[EvidenceRecord] = list(records)
        self.events: list[dict] = [dict(event) for event in events]
        self._validate()

    def _validate(self):
        ids = [record.evidence_id for record in self.records]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate evidence id")
        for index, record in enumerate(self.records, start=1):
            if record.evidence_id != f"ev-{index:06d}":
                raise ValueError("evidence ids must be contiguous and ordered")
            if record.state not in {"ACTIVE", "RETRACTED", "SUPERSEDED"}:
                raise ValueError("invalid evidence state")
            if record.state == "ACTIVE" and (record.superseded_by or record.retraction_reason):
                raise ValueError("active evidence cannot carry closure metadata")
            if record.state == "RETRACTED" and not record.retraction_reason:
                raise ValueError("retracted evidence requires a reason")
            if record.state == "SUPERSEDED" and not record.superseded_by:
                raise ValueError("superseded evidence requires a replacement")
        for index, event in enumerate(self.events, start=1):
            if event.get("sequence") != index:
                raise ValueError("event sequence must be contiguous and ordered")
            if event.get("type") not in {"OBSERVED", "OBSERVATION_REJECTED", "RETRACTED", "CORRECTED"}:
                raise ValueError("invalid evidence lifecycle event")

    def _event(self, event_type, **payload):
        self.events.append({"sequence": len(self.events) + 1, "type": event_type, **payload})

    def observe(self, sentence: str, source: str = "user") -> dict:
        parsed = parse_sentence(sentence, source)
        if parsed.fact is None:
            self._event("OBSERVATION_REJECTED", source=source, text=sentence,
                        status=parsed.status, reason=parsed.reason)
            return {"status": parsed.status, "evidence_id": None, "reason": parsed.reason}
        evidence_id = f"ev-{len(self.records) + 1:06d}"
        self.records.append(EvidenceRecord(evidence_id, parsed.fact))
        self._event("OBSERVED", evidence_id=evidence_id, source=source,
                    statement=sentence)
        return {"status": "RECORDED", "evidence_id": evidence_id}

    def _active_record(self, evidence_id: str) -> EvidenceRecord:
        for record in self.records:
            if record.evidence_id == evidence_id:
                if record.state != "ACTIVE":
                    raise ValueError("only active evidence can be changed")
                return record
        raise KeyError(evidence_id)

    def retract(self, evidence_id: str, reason: str) -> dict:
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("retraction reason must be non-empty")
        record = self._active_record(evidence_id)
        index = self.records.index(record)
        self.records[index] = EvidenceRecord(record.evidence_id, record.fact,
                                             "RETRACTED", None, reason.strip())
        self._event("RETRACTED", evidence_id=evidence_id, reason=reason.strip())
        return {"status": "RETRACTED", "evidence_id": evidence_id}

    def correct(self, evidence_id: str, replacement: str, source: str, reason: str) -> dict:
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("correction reason must be non-empty")
        old = self._active_record(evidence_id)
        parsed = parse_sentence(replacement, source)
        if parsed.fact is None:
            raise ValueError(f"replacement is not a supported fact: {parsed.reason}")
        new_id = f"ev-{len(self.records) + 1:06d}"
        old_index = self.records.index(old)
        # Validate the replacement before changing the old record: failed corrections
        # leave the evidence ledger unchanged.
        self.records.append(EvidenceRecord(new_id, parsed.fact))
        self.records[old_index] = EvidenceRecord(old.evidence_id, old.fact,
                                                 "SUPERSEDED", new_id, reason.strip())
        self._event("CORRECTED", old_evidence_id=evidence_id,
                    new_evidence_id=new_id, source=source, reason=reason.strip())
        return {"status": "CORRECTED", "old_evidence_id": evidence_id,
                "new_evidence_id": new_id}

    def active_memory(self) -> FactMemory:
        return FactMemory(record.fact for record in self.records if record.state == "ACTIVE")

    def query(self, subject: str, relation: str, obj: str) -> dict:
        return InferenceEngine(self.active_memory()).query(subject, relation, obj)

    def snapshot(self) -> dict:
        return {
            "schema_version": SCHEMA_VERSION,
            "records": [{"evidence_id": r.evidence_id, "fact": asdict(r.fact),
                         "state": r.state, "superseded_by": r.superseded_by,
                         "retraction_reason": r.retraction_reason} for r in self.records],
            "events": [dict(event) for event in self.events],
        }

    @classmethod
    def restore(cls, payload: dict) -> "EvidenceLifecycle":
        if not isinstance(payload, dict) or payload.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("unsupported evidence lifecycle snapshot schema")
        if not isinstance(payload.get("records"), list) or not isinstance(payload.get("events"), list):
            raise ValueError("snapshot records and events must be lists")
        records = []
        for item in payload["records"]:
            if not isinstance(item, dict) or not isinstance(item.get("fact"), dict):
                raise ValueError("invalid evidence record")
            records.append(EvidenceRecord(
                item["evidence_id"], Fact(**item["fact"]), item["state"],
                item.get("superseded_by"), item.get("retraction_reason")))
        return cls(records, payload["events"])
