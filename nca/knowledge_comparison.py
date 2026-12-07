"""Source-grounded comparison of two claims and append-only revision proposals.

The injected comparator proposes a relation; this module validates references
and persists a review proposal. It never changes the lifecycle of old claims
or decides empirical truth.
"""
from __future__ import annotations

import copy
import hashlib
from datetime import datetime, timezone
from typing import Any, Callable

from nca.knowledge_archive import KnowledgeArchive, validate_record_set
from nca.knowledge_records import seal_record

RELATIONS = {"SUPPORTS", "CONTRADICTS", "REFINES", "UNRELATED", "UNCERTAIN"}
_DECISION_KEYS = {"relation", "rationale", "evidence_refs", "missing_information"}


class KnowledgeComparisonError(ValueError):
    pass


def _stable_id(kind: str, value: str) -> str:
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:32]
    return f"{kind}:{digest}"


def _ref(record: dict) -> dict:
    return {
        "record_id": record["record_id"],
        "record_type": record["record_type"],
        "digest": record["content_digest"],
    }


def _record(
    *, record_id: str, record_type: str, created_at: str,
    producer_id: str, producer_version: str, parents: list[dict],
    payload: dict, lifecycle_reason: str,
) -> dict:
    row = {
        "schema": "NCA-KNOWLEDGE-RECORD",
        "schema_version": "1.0.0",
        "record_id": record_id,
        "record_type": record_type,
        "created_at": created_at,
        "origin_node": "nca:knowledge-comparison",
        "producer": {"name": producer_id, "version": producer_version},
        "provenance": {"method": "source_grounded_claim_comparison", "parents": parents},
        "access": {"classification": "INTERNAL"},
        "retention": {"class": "PERMANENT_RESEARCH"},
        "lifecycle": {"state": "UNDER_REVIEW", "reason": lifecycle_reason},
        "content_digest": "sha256:" + "0" * 64,
        "payload": payload,
    }
    return seal_record(row)


def compare_claims_and_propose_revision(
    *,
    archive: KnowledgeArchive,
    records: list[dict],
    older_claim_id: str,
    newer_claim_id: str,
    comparator: Callable[[dict, dict, list[dict]], dict],
    comparator_id: str,
    comparator_version: str,
    created_at: str | None = None,
) -> dict:
    """Compare an explicitly selected claim pair and persist review proposals.

    records must be a closed archive record set containing both claims and
    their source/evidence dependencies. A comparator is required; no lexical
    or heuristic contradiction inference is performed here.
    """
    if not isinstance(archive, KnowledgeArchive):
        raise TypeError("archive must be a KnowledgeArchive")
    if not callable(comparator):
        raise KnowledgeComparisonError("an explicit comparator is required")
    for value, field, limit in (
        (older_claim_id, "older_claim_id", 200),
        (newer_claim_id, "newer_claim_id", 200),
        (comparator_id, "comparator_id", 200),
        (comparator_version, "comparator_version", 100),
    ):
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            raise KnowledgeComparisonError(f"{field} must be a non-empty string")
    if older_claim_id == newer_claim_id:
        raise KnowledgeComparisonError("claim IDs must be different")
    try:
        validate_record_set(records)
    except (TypeError, ValueError) as exc:
        raise KnowledgeComparisonError(f"input record set is not closed and valid: {exc}") from exc

    by_id = {row["record_id"]: row for row in records}
    older = by_id.get(older_claim_id)
    newer = by_id.get(newer_claim_id)
    if older is None or newer is None:
        raise KnowledgeComparisonError("both claims must exist in the supplied record set")
    if older["record_type"] != "claim" or newer["record_type"] != "claim":
        raise KnowledgeComparisonError("both selected records must be claims")

    older_sources = {x["record_id"] for x in older["provenance"].get("source_refs", [])}
    newer_sources = {x["record_id"] for x in newer["provenance"].get("source_refs", [])}
    if not older_sources or not newer_sources:
        raise KnowledgeComparisonError("both claims require explicit source provenance")
    if older_sources == newer_sources:
        raise KnowledgeComparisonError("comparison requires claims from distinct source records")

    older_evidence_refs = (
        older["payload"].get("supporting_evidence", [])
        + older["payload"].get("counter_evidence", [])
    )
    newer_evidence_refs = (
        newer["payload"].get("supporting_evidence", [])
        + newer["payload"].get("counter_evidence", [])
    )
    older_evidence_ids = {x["record_id"] for x in older_evidence_refs}
    newer_evidence_ids = {x["record_id"] for x in newer_evidence_refs}
    eligible_evidence_ids = older_evidence_ids | newer_evidence_ids
    evidence_rows = [
        copy.deepcopy(by_id[key])
        for key in sorted(eligible_evidence_ids)
        if key in by_id and by_id[key]["record_type"] == "evidence"
    ]
    if len(evidence_rows) != len(eligible_evidence_ids):
        raise KnowledgeComparisonError("claim evidence references must resolve to evidence records")

    raw = comparator(copy.deepcopy(older), copy.deepcopy(newer), copy.deepcopy(evidence_rows))
    if not isinstance(raw, dict) or set(raw) != _DECISION_KEYS:
        raise KnowledgeComparisonError("comparator returned an invalid decision shape")
    relation = raw["relation"]
    if relation not in RELATIONS:
        raise KnowledgeComparisonError("comparator returned an unsupported relation")
    rationale = raw["rationale"]
    if not isinstance(rationale, str) or not rationale.strip() or len(rationale) > 5000:
        raise KnowledgeComparisonError("comparator rationale must be non-empty and <= 5000 chars")
    refs = raw["evidence_refs"]
    if not isinstance(refs, list) or any(not isinstance(x, str) for x in refs):
        raise KnowledgeComparisonError("evidence_refs must be an array of record IDs")
    if len(refs) != len(set(refs)) or any(x not in eligible_evidence_ids for x in refs):
        raise KnowledgeComparisonError("evidence_refs contain duplicates or evidence outside the selected claims")
    if relation in {"SUPPORTS", "CONTRADICTS", "REFINES"}:
        if not refs or not (set(refs) & older_evidence_ids) or not (set(refs) & newer_evidence_ids):
            raise KnowledgeComparisonError("a substantive comparison must cite evidence from both claims")
    missing = raw["missing_information"]
    if not isinstance(missing, list) or any(not isinstance(x, str) or not x.strip() for x in missing):
        raise KnowledgeComparisonError("missing_information must contain non-empty strings")
    if len(missing) != len(set(missing)):
        raise KnowledgeComparisonError("missing_information contains duplicates")
    if relation == "UNCERTAIN" and not missing:
        raise KnowledgeComparisonError("UNCERTAIN comparison requires missing_information")
    if relation != "UNCERTAIN" and missing:
        raise KnowledgeComparisonError("missing_information is only valid for UNCERTAIN comparison")

    timestamp = created_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    try:
        datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except (AttributeError, ValueError) as exc:
        raise KnowledgeComparisonError("created_at must be an ISO-8601 date-time") from exc

    parents = [_ref(older), _ref(newer)]
    selected_evidence = [_ref(by_id[key]) for key in refs]
    pair_key = older["content_digest"] + ":" + newer["content_digest"] + ":" + comparator_id + ":" + comparator_version
    relation_record = _record(
        record_id=_stable_id("claim-comparison", pair_key),
        record_type="relation",
        created_at=timestamp,
        producer_id=comparator_id,
        producer_version=comparator_version,
        parents=parents,
        lifecycle_reason="Comparison proposal; requires independent review",
        payload={
            "subject": _ref(older),
            "predicate": relation,
            "object": _ref(newer),
            "scope": "claim_comparison",
            "evidence_refs": selected_evidence,
        },
    )
    outputs = [relation_record]
    uncertainty_record = None
    correction_record = None

    if relation in {"CONTRADICTS", "UNCERTAIN"}:
        uncertainty_kind = "CONFLICT" if relation == "CONTRADICTS" else "INSUFFICIENT_EVIDENCE"
        uncertainty_record = _record(
            record_id=_stable_id("uncertainty", pair_key + ":" + relation),
            record_type="uncertainty",
            created_at=timestamp,
            producer_id=comparator_id,
            producer_version=comparator_version,
            parents=parents,
            lifecycle_reason="Uncertainty proposal; does not alter the target claim",
            payload={
                "target_ref": _ref(older),
                "uncertainty_kind": uncertainty_kind,
                "reason": rationale,
                "missing_information": missing if relation == "UNCERTAIN" else [],
                "competing_interpretations": [older["payload"]["proposition"], newer["payload"]["proposition"]],
                "resolution_criteria": ["Review both source passages and their scope", "Assess source quality and independence"],
            },
        )
        outputs.append(uncertainty_record)

    if relation == "CONTRADICTS":
        correction_record = _record(
            record_id=_stable_id("correction-proposal", pair_key),
            record_type="correction",
            created_at=timestamp,
            producer_id=comparator_id,
            producer_version=comparator_version,
            parents=parents + [_ref(uncertainty_record)],
            lifecycle_reason="Proposed dispute only; human or policy review required",
            payload={
                "target_ref": _ref(older),
                "action": "DISPUTE",
                "reason": rationale,
                "supporting_evidence": selected_evidence,
                "reviewer_ref": comparator_id,
            },
        )
        outputs.append(correction_record)

    event = _record(
        record_id=_stable_id("comparison-event", pair_key),
        record_type="learning_event",
        created_at=timestamp,
        producer_id="nca.knowledge_comparison",
        producer_version="0.1",
        parents=parents,
        lifecycle_reason="Append-only comparison event",
        payload={
            "event_type": "REVIEW",
            "input_digests": [older["content_digest"], newer["content_digest"]],
            "output_refs": [_ref(row) for row in outputs],
            "method": "source_grounded_claim_comparison",
            "method_version": "0.1",
            "model_version": comparator_version,
            "evaluation_status": "PENDING",
        },
    )
    outputs.append(event)

    combined = list(records) + outputs
    try:
        validation = validate_record_set(combined)
    except (TypeError, ValueError) as exc:
        raise KnowledgeComparisonError(f"comparison output failed closed-set validation: {exc}") from exc

    blob_digests = [archive.put_record(row) for row in outputs]
    return {
        "older_claim_id": older_claim_id,
        "newer_claim_id": newer_claim_id,
        "relation": relation,
        "rationale": rationale,
        "record_ids": [row["record_id"] for row in outputs],
        "record_blob_digests": blob_digests,
        "validation": validation,
        "revision_proposal": "DISPUTE" if correction_record else "NONE",
        "old_claim_lifecycle_unchanged": True,
        "distinct_sources_are_proven_independent": False,
        "truth_assessment_performed": False,
    }
