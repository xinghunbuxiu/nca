"""Append-only, explicitly reviewed knowledge revision decisions.

A reviewed decision emits new records; it never edits the original claim or
the original dispute proposal. Consumers derive effective claim state from
accepted correction records rather than mutating historical records.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from typing import Any

from nca.knowledge_archive import KnowledgeArchive, validate_record_set
from nca.knowledge_records import seal_record


class KnowledgeRevisionError(ValueError):
    pass


DECISIONS = {"APPROVE_SUPERSESSION", "REJECT_PROPOSAL"}


def _ref(record: dict[str, Any]) -> dict[str, str]:
    return {"record_id": record["record_id"], "record_type": record["record_type"],
            "digest": record["content_digest"]}


def _stable_id(kind: str, key: str) -> str:
    return kind + ":" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:32]


def _record(*, record_id: str, record_type: str, created_at: str,
            producer_id: str, parents: list[dict], payload: dict,
            lifecycle_state: str, lifecycle_reason: str) -> dict:
    return seal_record({
        "schema": "NCA-KNOWLEDGE-RECORD", "schema_version": "1.0.0",
        "record_id": record_id, "record_type": record_type, "created_at": created_at,
        "origin_node": "nca:knowledge-revision",
        "producer": {"name": producer_id, "version": "0.1"},
        "provenance": {"method": "reviewed_append_only_knowledge_revision",
                       "method_version": "0.1", "parents": parents},
        "access": {"classification": "INTERNAL"},
        "retention": {"class": "PERMANENT_RESEARCH"},
        "lifecycle": {"state": lifecycle_state, "reason": lifecycle_reason},
        "content_digest": "sha256:" + "0" * 64, "payload": payload,
    })


def review_dispute_proposal(*, archive: KnowledgeArchive, records: list[dict],
                            dispute_correction_id: str, reviewer_id: str,
                            decision: str, rationale: str,
                            created_at: str | None = None) -> dict[str, Any]:
    """Append an explicit review decision for a source-grounded CONTRADICTS proposal."""
    if not isinstance(archive, KnowledgeArchive):
        raise TypeError("archive must be a KnowledgeArchive")
    for value, field, limit in (
        (dispute_correction_id, "dispute_correction_id", 200),
        (reviewer_id, "reviewer_id", 500), (rationale, "rationale", 5000),
    ):
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            raise KnowledgeRevisionError(f"{field} must be non-empty bounded text")
    if decision not in DECISIONS:
        raise KnowledgeRevisionError("unsupported review decision")
    try:
        validate_record_set(records)
    except (TypeError, ValueError) as exc:
        raise KnowledgeRevisionError(f"input record set is not closed and valid: {exc}") from exc
    by_id = {row["record_id"]: row for row in records}
    proposal = by_id.get(dispute_correction_id)
    if proposal is None or proposal["record_type"] != "correction":
        raise KnowledgeRevisionError("dispute correction proposal does not exist")
    if proposal["payload"]["action"] != "DISPUTE":
        raise KnowledgeRevisionError("only DISPUTE proposals can be reviewed")
    if proposal["lifecycle"]["state"] != "UNDER_REVIEW":
        raise KnowledgeRevisionError("proposal must remain UNDER_REVIEW before review")
    prior_decision = any(
        row["record_type"] == "correction"
        and row["record_id"] != dispute_correction_id
        and row["lifecycle"]["state"] in {"ACCEPTED", "REJECTED"}
        and any(parent["record_id"] == dispute_correction_id
                for parent in row["provenance"].get("parents", []))
        for row in records
    )
    if prior_decision:
        raise KnowledgeRevisionError("proposal already has a recorded review decision")
    target = by_id.get(proposal["payload"]["target_ref"]["record_id"])
    if target is None or target["record_type"] != "claim":
        raise KnowledgeRevisionError("dispute target must resolve to a claim")
    if target["lifecycle"]["state"] in {"REJECTED", "RETRACTED", "SUPERSEDED"}:
        raise KnowledgeRevisionError("target claim is no longer eligible for dispute review")
    relation = next((row for row in records if row["record_type"] == "relation"
        and row["payload"]["predicate"] == "CONTRADICTS"
        and row["payload"]["subject"]["record_id"] == target["record_id"]
        and row["payload"]["object"]["record_id"] != target["record_id"]), None)
    if relation is None:
        raise KnowledgeRevisionError("a source-grounded CONTRADICTS relation is required")
    replacement = by_id.get(relation["payload"]["object"]["record_id"])
    if replacement is None or replacement["record_type"] != "claim":
        raise KnowledgeRevisionError("replacement claim does not resolve")
    if replacement["lifecycle"]["state"] in {"REJECTED", "RETRACTED", "SUPERSEDED", "DISPUTED"}:
        raise KnowledgeRevisionError("replacement claim is not eligible")
    evidence_ids = {ref["record_id"] for ref in proposal["payload"].get("supporting_evidence", [])}
    old_evidence = {ref["record_id"] for ref in
        target["payload"].get("supporting_evidence", []) + target["payload"].get("counter_evidence", [])}
    new_evidence = {ref["record_id"] for ref in
        replacement["payload"].get("supporting_evidence", []) + replacement["payload"].get("counter_evidence", [])}
    if not evidence_ids or not evidence_ids.intersection(old_evidence) or not evidence_ids.intersection(new_evidence):
        raise KnowledgeRevisionError("review evidence must cover both compared claims")
    timestamp = created_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    try:
        datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except (AttributeError, ValueError) as exc:
        raise KnowledgeRevisionError("created_at must be an ISO-8601 date-time") from exc

    key = ":".join((proposal["content_digest"], reviewer_id, decision, rationale))
    approved = decision == "APPROVE_SUPERSESSION"
    correction = _record(
        record_id=_stable_id("reviewed-correction", key), record_type="correction",
        created_at=timestamp, producer_id=reviewer_id,
        parents=[_ref(proposal), _ref(target), _ref(replacement)],
        payload={
            "target_ref": _ref(target), "action": "SUPERSEDE" if approved else "DISPUTE",
            "reason": rationale,
            **({"replacement_ref": _ref(replacement)} if approved else {}),
            "supporting_evidence": [_ref(by_id[item]) for item in sorted(evidence_ids)],
            "reviewer_ref": reviewer_id,
        },
        lifecycle_state="ACCEPTED" if approved else "REJECTED",
        lifecycle_reason="Explicit review disposition; historical claims remain immutable",
    )
    event = _record(
        record_id=_stable_id("revision-review-event", key), record_type="learning_event",
        created_at=timestamp, producer_id="nca.knowledge_revision",
        parents=[_ref(proposal), _ref(target), _ref(replacement), _ref(correction)],
        payload={
            "event_type": "CORRECT" if approved else "EVALUATE",
            "input_digests": [proposal["content_digest"], target["content_digest"], replacement["content_digest"]],
            "output_refs": [_ref(correction)],
            "method": "reviewed_append_only_knowledge_revision",
            "method_version": "0.1", "model_version": "human-review",
            "evaluation_status": "PASS" if approved else "FAIL",
        },
        lifecycle_state="ACCEPTED" if approved else "REJECTED",
        lifecycle_reason="Review decision event",
    )
    outputs = [correction, event]
    try:
        validation = validate_record_set(records + outputs)
    except (TypeError, ValueError) as exc:
        raise KnowledgeRevisionError(f"review output failed closed-set validation: {exc}") from exc
    digests = [archive.put_record(row) for row in outputs]
    return {
        "decision": decision, "target_claim_id": target["record_id"],
        "replacement_claim_id": replacement["record_id"],
        "record_ids": [row["record_id"] for row in outputs],
        "record_blob_digests": digests, "validation": validation,
        "historical_claims_mutated": False,
        "effective_target_state": "SUPERSEDED" if approved else target["lifecycle"]["state"],
        "proposal_disposition": "ACCEPTED" if approved else "REJECTED",
    }
