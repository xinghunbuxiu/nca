"""Isolated schema-v2 candidate joining evidence lifecycle and cognitive interactions.

This is a research candidate, not a replacement for CognitiveCycle. Historical
answers are audit records only; every new answer is recomputed from ACTIVE evidence.
"""
from __future__ import annotations

from copy import deepcopy

from .evidence_lifecycle import EvidenceLifecycle
from .evidence_projection import EvidenceProjection
from .facts import Fact, FactMemory
from .inference import InferenceEngine

SCHEMA_VERSION = 2




class LifecycleCognitiveCycle:
    """Versioned integration experiment; the legacy schema-v1 cycle is untouched."""

    def __init__(self, lifecycle: EvidenceLifecycle | None = None, interactions=()):
        source_lifecycle = lifecycle if lifecycle is not None else EvidenceLifecycle()
        self._lifecycle = EvidenceLifecycle.restore(source_lifecycle.snapshot())
        self._interactions = deepcopy(list(interactions))
        self._validate_interactions()

    @property
    def lifecycle(self) -> EvidenceLifecycle:
        """Return a detached lifecycle view; mutate state through cycle methods."""
        return EvidenceLifecycle.restore(self._lifecycle.snapshot())

    @property
    def interactions(self) -> list[dict]:
        """Return a detached view so callers cannot mutate recorded history."""
        return deepcopy(self._interactions)

    def observe(self, text: str, source: str = "user") -> dict:
        return self._lifecycle.observe(text, source)

    def retract(self, evidence_id: str, reason: str) -> dict:
        return self._lifecycle.retract(evidence_id, reason)

    def correct(self, evidence_id: str, replacement: str, source: str, reason: str) -> dict:
        return self._lifecycle.correct(evidence_id, replacement, source, reason)

    def ask(self, question: str) -> dict:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question must be a non-empty string")
        projection = EvidenceProjection(self._lifecycle)
        result = InferenceEngine(projection.memory).answer_question(question)
        result = dict(result)
        result["proofs"] = projection.annotate_proofs(result.get("proofs", []))
        ids = sorted({evidence_id for proof in result["proofs"]
                      for fact in proof["facts"] for evidence_id in fact["evidence_ids"]})
        self._interactions.append({
            "sequence": len(self._interactions) + 1,
            "type": "QUESTION_ANSWERED",
            "question": question,
            "status": result.get("status", "UNKNOWN"),
            "lifecycle_event_sequence": len(self._lifecycle.events),
            "evidence_ids": ids,
            "result": result,
        })
        return deepcopy(result)

    def _validate_interactions(self) -> None:
        expected_fields = {
            "sequence", "type", "question", "status",
            "lifecycle_event_sequence", "evidence_ids", "result",
        }
        previous_lifecycle_sequence = 0
        lifecycle_events = self._lifecycle.events
        records = {record.evidence_id: record for record in self._lifecycle.records}
        event_cursor = 0
        active_ids: set[str] = set()
        cached_boundary = None
        historical_memory = None
        ids_by_fact = None
        for index, event in enumerate(self._interactions, start=1):
            if not isinstance(event, dict) or set(event) != expected_fields:
                raise ValueError("invalid cognitive interaction event schema")
            if (type(event["sequence"]) is not int or event["sequence"] != index
                    or event["type"] != "QUESTION_ANSWERED"
                    or not isinstance(event["question"], str) or not event["question"].strip()
                    or not isinstance(event["status"], str)
                    or not isinstance(event["evidence_ids"], list)
                    or not all(isinstance(item, str) for item in event["evidence_ids"])
                    or len(set(event["evidence_ids"])) != len(event["evidence_ids"])
                    or not isinstance(event["result"], dict)):
                raise ValueError("invalid cognitive interaction event fields")
            boundary = event["lifecycle_event_sequence"]
            if (type(boundary) is not int or boundary < previous_lifecycle_sequence
                    or boundary > len(lifecycle_events)):
                raise ValueError("interaction lifecycle boundaries must be ordered and valid")
            previous_lifecycle_sequence = boundary
            while event_cursor < boundary:
                lifecycle_event = lifecycle_events[event_cursor]
                kind = lifecycle_event["type"]
                if kind == "OBSERVED":
                    active_ids.add(lifecycle_event["evidence_id"])
                elif kind == "RETRACTED":
                    active_ids.discard(lifecycle_event["evidence_id"])
                elif kind == "CORRECTED":
                    active_ids.discard(lifecycle_event["old_evidence_id"])
                    active_ids.add(lifecycle_event["new_evidence_id"])
                event_cursor += 1
            active_at_answer = active_ids
            result = event["result"]
            if result.get("status") != event["status"] or not isinstance(result.get("proofs"), list):
                raise ValueError("interaction result does not match its summary")
            referenced = set()
            for proof in result["proofs"]:
                if not isinstance(proof, dict) or not isinstance(proof.get("facts"), list):
                    raise ValueError("invalid historical proof")
                for fact_data in proof["facts"]:
                    if not isinstance(fact_data, dict):
                        raise ValueError("invalid historical proof fact")
                    evidence_ids = fact_data.get("evidence_ids")
                    if (not isinstance(evidence_ids, list) or not evidence_ids
                            or not all(isinstance(item, str) for item in evidence_ids)
                            or len(set(evidence_ids)) != len(evidence_ids)):
                        raise ValueError("historical proof fact has invalid evidence IDs")
                    fact_fields = {key: fact_data.get(key) for key in
                                   ("subject", "relation", "object", "polarity", "evidence", "source")}
                    for evidence_id in evidence_ids:
                        record = records.get(evidence_id)
                        if (not isinstance(evidence_id, str) or evidence_id not in active_at_answer
                                or record is None
                                or {key: getattr(record.fact, key) for key in fact_fields} != fact_fields):
                            raise ValueError("historical proof references evidence not active at answer time")
                        referenced.add(evidence_id)
            if sorted(referenced) != sorted(event["evidence_ids"]):
                raise ValueError("interaction evidence ID summary does not match its proofs")

            # Recompute the historical answer from evidence active at this exact
            # lifecycle boundary, not from today's ACTIVE projection or cached proof.
            if cached_boundary != boundary:
                historical_memory = FactMemory()
                ids_by_fact = {}
                for evidence_id in sorted(active_at_answer):
                    record = records[evidence_id]
                    historical_memory.add(record.fact)
                    ids_by_fact.setdefault(record.fact.key(), []).append(evidence_id)
                cached_boundary = boundary
            expected = InferenceEngine(historical_memory).answer_question(event["question"])
            for proof in expected.get("proofs", []):
                for fact_data in proof["facts"]:
                    fact = Fact(**fact_data)
                    fact_data["evidence_ids"] = list(ids_by_fact[fact.key()])
            if expected != result:
                raise ValueError("historical answer does not match lifecycle state at answer time")

    def snapshot(self) -> dict:
        return {
            "schema_version": SCHEMA_VERSION,
            "lifecycle": self._lifecycle.snapshot(),
            "interactions": deepcopy(self._interactions),
        }

    @classmethod
    def restore(cls, payload: dict) -> "LifecycleCognitiveCycle":
        if (not isinstance(payload, dict)
                or set(payload) != {"schema_version", "lifecycle", "interactions"}
                or type(payload.get("schema_version")) is not int
                or payload.get("schema_version") != SCHEMA_VERSION
                or not isinstance(payload.get("interactions"), list)):
            raise ValueError("unsupported lifecycle cognitive-cycle snapshot schema")
        lifecycle = EvidenceLifecycle.restore(payload["lifecycle"])
        return cls(lifecycle, payload["interactions"])
