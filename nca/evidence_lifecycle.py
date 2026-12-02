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
        record_by_id = {}
        seen_ids = set()
        for index, record in enumerate(self.records, start=1):
            if not isinstance(record, EvidenceRecord):
                raise ValueError("invalid evidence record type")
            if not isinstance(record.evidence_id, str):
                raise ValueError("evidence id must be a string")
            if record.evidence_id in seen_ids:
                raise ValueError("duplicate evidence id")
            seen_ids.add(record.evidence_id)
            expected_id = f"ev-{index:06d}"
            if record.evidence_id != expected_id:
                raise ValueError("evidence ids must be contiguous and ordered")
            if not isinstance(record.fact, Fact):
                raise ValueError("evidence fact must be a Fact")
            fact = record.fact
            if (not all(isinstance(value, str) for value in
                        (fact.subject, fact.relation, fact.object, fact.evidence, fact.source))
                    or type(fact.polarity) is not bool):
                raise ValueError("invalid evidence fact field types")
            if parse_sentence(fact.evidence, fact.source).fact != fact:
                raise ValueError("evidence fact does not match its source statement")
            if not isinstance(record.state, str) or record.state not in {
                    "ACTIVE", "RETRACTED", "SUPERSEDED"}:
                raise ValueError("invalid evidence state")
            if record.superseded_by is not None and not isinstance(record.superseded_by, str):
                raise ValueError("supersession target must be a string")
            if record.retraction_reason is not None and not isinstance(record.retraction_reason, str):
                raise ValueError("lifecycle reason must be a string")
            if record.state == "ACTIVE" and (record.superseded_by or record.retraction_reason):
                raise ValueError("active evidence cannot carry closure metadata")
            if record.state == "RETRACTED":
                if not record.retraction_reason or record.superseded_by:
                    raise ValueError("retracted evidence requires only a retraction reason")
            if record.state == "SUPERSEDED":
                if not record.superseded_by or not record.retraction_reason:
                    raise ValueError("superseded evidence requires a replacement and reason")
                target_index = index
                for candidate_index, candidate in enumerate(self.records, start=1):
                    if candidate.evidence_id == record.superseded_by:
                        target_index = candidate_index
                        break
                if target_index <= index:
                    raise ValueError("supersession target must exist and be a later record")
            record_by_id[record.evidence_id] = record

        introduced = {}
        closed = {}
        active_ids = set()
        next_evidence_number = 1
        event_fields = {
            "OBSERVATION_REJECTED": {"sequence", "type", "source", "text", "status", "reason"},
            "OBSERVED": {"sequence", "type", "evidence_id", "source", "statement"},
            "RETRACTED": {"sequence", "type", "evidence_id", "reason"},
            "CORRECTED": {"sequence", "type", "old_evidence_id", "new_evidence_id",
                          "source", "reason", "statement"},
        }
        for index, event in enumerate(self.events, start=1):
            if not isinstance(event, dict):
                raise ValueError("invalid evidence lifecycle event")
            if type(event.get("sequence")) is not int or event.get("sequence") != index:
                raise ValueError("event sequence must be contiguous and ordered")
            event_type = event.get("type")
            if (not isinstance(event_type, str) or event_type not in event_fields
                    or set(event) != event_fields[event_type]):
                raise ValueError("invalid evidence lifecycle event schema")
            if event_type == "OBSERVATION_REJECTED":
                source, statement = event.get("source"), event.get("text")
                if (not isinstance(source, str) or not isinstance(statement, str)
                        or not isinstance(event.get("status"), str)
                        or not isinstance(event.get("reason"), str)):
                    raise ValueError("rejected observation event requires typed source, text, status, and reason")
                parsed = parse_sentence(statement, source)
                if (parsed.fact is not None or event.get("status") != parsed.status
                        or event.get("reason") != parsed.reason):
                    raise ValueError("rejected observation event does not match parser result")
                continue
            if event_type == "OBSERVED":
                if not all(isinstance(event.get(key), str) for key in ("evidence_id", "source", "statement")):
                    raise ValueError("observation event fields must be strings")
                evidence_id = event.get("evidence_id")
                record = record_by_id.get(evidence_id)
                if record is None or record.fact.source != event.get("source"):
                    raise ValueError("observation event references unknown or mismatched evidence")
                parsed = parse_sentence(event.get("statement", ""), event.get("source", ""))
                if parsed.fact != record.fact:
                    raise ValueError("observation statement does not match its evidence fact")
                expected_id = f"ev-{next_evidence_number:06d}"
                if evidence_id != expected_id:
                    raise ValueError("evidence introduction events violate creation order")
                if evidence_id in introduced:
                    raise ValueError("evidence record has multiple introduction events")
                introduced[evidence_id] = event_type
                active_ids.add(evidence_id)
                next_evidence_number += 1
            elif event_type == "RETRACTED":
                if not isinstance(event.get("evidence_id"), str) or not isinstance(event.get("reason"), str):
                    raise ValueError("retraction event fields must be strings")
                evidence_id = event.get("evidence_id")
                record = record_by_id.get(evidence_id)
                if (record is None or record.state != "RETRACTED"
                        or record.retraction_reason != event.get("reason")):
                    raise ValueError("retraction event does not match its evidence record")
                if evidence_id not in introduced or evidence_id in closed or evidence_id not in active_ids:
                    raise ValueError("retraction must follow one active observation")
                closed[evidence_id] = event_type
                active_ids.remove(evidence_id)
            elif event_type == "CORRECTED":
                if not all(isinstance(event.get(key), str) for key in
                           ("old_evidence_id", "new_evidence_id", "source", "reason", "statement")):
                    raise ValueError("correction event fields must be strings")
                old_id = event.get("old_evidence_id")
                new_id = event.get("new_evidence_id")
                old_record = record_by_id.get(old_id)
                new_record = record_by_id.get(new_id)
                if (old_record is None or new_record is None
                        or old_record.state != "SUPERSEDED"
                        or old_record.superseded_by != new_id
                        or old_record.retraction_reason != event.get("reason")
                        or new_record.fact.source != event.get("source")):
                    raise ValueError("correction event does not match its evidence records")
                parsed = parse_sentence(event.get("statement", ""), event.get("source", ""))
                if parsed.fact != new_record.fact:
                    raise ValueError("correction statement does not match replacement fact")
                expected_id = f"ev-{next_evidence_number:06d}"
                if (old_id not in introduced or old_id in closed or old_id not in active_ids
                        or new_id in introduced or new_id != expected_id):
                    raise ValueError("correction must follow one active observation in creation order")
                closed[old_id] = event_type
                active_ids.remove(old_id)
                introduced[new_id] = event_type
                active_ids.add(new_id)
                next_evidence_number += 1

        for record in self.records:
            if record.evidence_id not in introduced:
                raise ValueError("evidence record has no introduction event")
            if record.state == "ACTIVE" and record.evidence_id in closed:
                raise ValueError("active evidence has a closure event")
            if record.state != "ACTIVE" and record.evidence_id not in closed:
                raise ValueError("closed evidence has no matching lifecycle event")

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
                    new_evidence_id=new_id, source=source, reason=reason.strip(),
                    statement=replacement)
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
        if (not isinstance(payload, dict)
                or set(payload) != {"schema_version", "records", "events"}
                or payload.get("schema_version") != SCHEMA_VERSION):
            raise ValueError("unsupported evidence lifecycle snapshot schema")
        if not isinstance(payload.get("records"), list) or not isinstance(payload.get("events"), list):
            raise ValueError("snapshot records and events must be lists")
        record_fields = {"evidence_id", "fact", "state", "superseded_by", "retraction_reason"}
        fact_fields = {"subject", "relation", "object", "polarity", "evidence", "source"}
        records = []
        for item in payload["records"]:
            if (not isinstance(item, dict) or set(item) != record_fields
                    or not isinstance(item.get("fact"), dict)
                    or set(item["fact"]) != fact_fields):
                raise ValueError("invalid evidence record schema")
            records.append(EvidenceRecord(
                item["evidence_id"], Fact(**item["fact"]), item["state"],
                item["superseded_by"], item["retraction_reason"]))
        return cls(records, payload["events"])
