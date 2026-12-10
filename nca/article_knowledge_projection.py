"""Project source-grounded article interpretations into portable knowledge records.

This adapter stores candidate interpretations only. It does not assess truth,
promote claims, or make the local archive a distributed authority.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any

from nca.article_interpretation import ArticleInterpretation
from nca.cognition import Observation
from nca.knowledge_archive import KnowledgeArchive, validate_record_set
from nca.knowledge_records import seal_record


def _stable_id(kind: str, value: str) -> str:
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:32]
    return f"{kind}:{digest}"


def _ref(record: dict) -> dict:
    return {
        "record_id": record["record_id"],
        "record_type": record["record_type"],
        "digest": record["content_digest"],
    }


def _base_record(
    *, record_id: str, record_type: str, created_at: str,
    producer_name: str, producer_version: str, source_ref: dict | None = None,
) -> dict:
    provenance: dict[str, Any] = {"method": "article_interpretation_projection"}
    if source_ref is not None:
        provenance["source_refs"] = [source_ref]
    return {
        "schema": "NCA-KNOWLEDGE-RECORD",
        "schema_version": "1.0.0",
        "record_id": record_id,
        "record_type": record_type,
        "created_at": created_at,
        "origin_node": "nca:article-projection",
        "producer": {"name": producer_name, "version": producer_version},
        "provenance": provenance,
        "access": {"classification": "INTERNAL"},
        "retention": {"class": "PERMANENT_RESEARCH"},
        "lifecycle": {"state": "UNDER_REVIEW"},
        "content_digest": "sha256:" + "0" * 64,
        "payload": {},
    }


def project_article_interpretation(
    *, archive: KnowledgeArchive, article: Observation,
    interpretation: ArticleInterpretation, created_at: str | None = None,
    language: str = "und", inference_result: Any | None = None,
) -> dict:
    """Persist one complete source + evidence + candidate knowledge record set.

    Character offsets from Python's source-grounded spans are converted to
    UTF-8 byte offsets for the portable knowledge-record locator contract.
    All records are validated as a closed set before any archive writes.
    """
    if not isinstance(archive, KnowledgeArchive):
        raise TypeError("archive must be a KnowledgeArchive")
    article.validate()
    interpretation.validate(article)
    if inference_result is not None:
        required = ("article_id", "backend_id", "backend_version", "raw_output", "raw_output_sha256", "frames")
        if any(not hasattr(inference_result, name) for name in required):
            raise TypeError("inference_result does not implement the semantic inference result contract")
        raw_inference = inference_result.raw_output
        if not isinstance(raw_inference, str) or not raw_inference:
            raise ValueError("inference_result.raw_output must be non-empty text")
        raw_digest = hashlib.sha256(raw_inference.encode("utf-8")).hexdigest()
        if inference_result.raw_output_sha256 != raw_digest:
            raise ValueError("inference result raw output digest mismatch")
        if inference_result.article_id != article.observation_id:
            raise ValueError("inference result belongs to a different article")
        if (inference_result.backend_id, inference_result.backend_version) != (
            interpretation.interpreter_id, interpretation.interpreter_version
        ):
            raise ValueError("inference backend identity does not match interpretation")
        frame_by_id = {frame.claim_id: frame for frame in inference_result.frames}
        for claim in interpretation.claims:
            if claim.semantic_frame is not None and frame_by_id.get(claim.claim_id) != claim.semantic_frame:
                raise ValueError("inference result frames do not match interpretation claims")
    if not isinstance(language, str) or not language.strip() or len(language) > 35:
        raise ValueError("language must be a non-empty language tag")
    timestamp = created_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    try:
        datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except (AttributeError, ValueError) as exc:
        raise ValueError("created_at must be an ISO-8601 date-time") from exc

    source_bytes = article.content.encode("utf-8")
    source_object_digest = "sha256:" + hashlib.sha256(source_bytes).hexdigest()
    source = _base_record(
        record_id=_stable_id("source", article.observation_id),
        record_type="source", created_at=timestamp,
        producer_name="nca.article_projection", producer_version="0.1",
    )
    source["lifecycle"] = {"state": "INGESTED"}
    source["payload"] = {
        "media_type": "text/plain; charset=utf-8",
        "byte_length": len(source_bytes),
        "object_digest": source_object_digest,
        "acquisition_method": "article_observation",
        "title": article.observation_id,
        "language": language,
        "provenance_note": f"source_id={article.source_id}",
    }
    source = seal_record(source)
    source_ref = _ref(source)

    records = [source]
    inference_output_record = None
    inference_output_bytes = None
    if inference_result is not None:
        inference_output_bytes = inference_result.raw_output.encode("utf-8")
        inference_output_digest = "sha256:" + hashlib.sha256(inference_output_bytes).hexdigest()
        inference_output_record = _base_record(
            record_id=_stable_id("evidence", article.observation_id + ":semantic-inference:" + inference_result.raw_output_sha256),
            record_type="evidence", created_at=timestamp,
            producer_name=inference_result.backend_id,
            producer_version=inference_result.backend_version,
            source_ref=source_ref,
        )
        inference_output_record["payload"] = {
            "evidence_kind": "OTHER",
            "source_ref": source_ref,
            "locator": {"structured_path": "semantic_inference.raw_backend_output"},
            "excerpt_digest": inference_output_digest,
            "collector": inference_result.backend_id,
            "method_version": inference_result.backend_version,
            "independence_status": "UNKNOWN",
        }
        inference_output_record = seal_record(inference_output_record)
        records.append(inference_output_record)
    evidence_by_span: dict[str, dict] = {}
    for span in interpretation.spans:
        prefix = article.content[:span.start].encode("utf-8")
        excerpt = span.text.encode("utf-8")
        byte_start = len(prefix)
        byte_end = byte_start + len(excerpt)
        evidence = _base_record(
            record_id=_stable_id("evidence", span.span_id),
            record_type="evidence", created_at=timestamp,
            producer_name=interpretation.interpreter_id,
            producer_version=interpretation.interpreter_version,
            source_ref=source_ref,
        )
        evidence["lifecycle"] = {"state": "EXTRACTED"}
        evidence["payload"] = {
            "evidence_kind": "SOURCE_STATEMENT",
            "source_ref": source_ref,
            "locator": {"byte_start": byte_start, "byte_end": byte_end},
            "excerpt_digest": "sha256:" + hashlib.sha256(excerpt).hexdigest(),
            "collector": interpretation.interpreter_id,
            "method_version": interpretation.interpreter_version,
            "independence_status": "UNKNOWN",
        }
        evidence = seal_record(evidence)
        evidence_by_span[span.span_id] = evidence
        records.append(evidence)

    concepts_by_id: dict[str, dict] = {}
    for candidate in interpretation.concepts:
        refs = [_ref(evidence_by_span[key]) for key in candidate.evidence_span_ids]
        concept = _base_record(
            record_id=_stable_id("concept", candidate.concept_id),
            record_type="concept", created_at=timestamp,
            producer_name=interpretation.interpreter_id,
            producer_version=interpretation.interpreter_version,
            source_ref=source_ref,
        )
        concept["payload"] = {
            "preferred_label": candidate.label,
            "language": language,
            "definition": candidate.description,
            "evidence_refs": refs,
        }
        concept = seal_record(concept)
        concepts_by_id[candidate.concept_id] = concept
        records.append(concept)

    claim_records_by_id: dict[str, dict] = {}
    attribution_by_claim_id = {
        node.claim_id: node.attribution
        for node in interpretation.argument_structure.nodes
    }
    for candidate in interpretation.claims:
        refs = [_ref(evidence_by_span[key]) for key in candidate.evidence_span_ids]
        attribution = attribution_by_claim_id.get(candidate.claim_id, "UNRESOLVED")
        claim_kind = (
            "SOURCE_ASSERTION"
            if attribution == "AUTHOR_STATED"
            else "NCA_INFERENCE"
        )
        claim = _base_record(
            record_id=_stable_id("claim", candidate.claim_id),
            record_type="claim", created_at=timestamp,
            producer_name=interpretation.interpreter_id,
            producer_version=interpretation.interpreter_version,
            source_ref=source_ref,
        )
        claim["provenance"]["parents"] = [
            _ref(concepts_by_id[key]) for key in candidate.concept_ids
        ]
        claim["payload"] = {
            "proposition": candidate.text,
            "claim_kind": claim_kind,
            "scope": f"source:{article.observation_id}",
            "qualifiers": {
                "attribution": attribution,
                "interpreter_claim_kind": candidate.claim_kind,
                "concept_refs": [_ref(concepts_by_id[key]) for key in candidate.concept_ids],
                **({"semantic_frame": candidate.semantic_frame.to_dict()} if candidate.semantic_frame is not None else {}),
            },
            "supporting_evidence": refs,
            "evaluation_method": "pending_evidence_assessment",
        }
        sealed_claim = seal_record(claim)
        claim_records_by_id[candidate.claim_id] = sealed_claim
        records.append(sealed_claim)

    for candidate in interpretation.relations:
        relation = _base_record(
            record_id=_stable_id("relation", candidate.relation_id),
            record_type="relation", created_at=timestamp,
            producer_name=interpretation.interpreter_id,
            producer_version=interpretation.interpreter_version,
            source_ref=source_ref,
        )
        relation["payload"] = {
            "subject": _ref(concepts_by_id[candidate.subject_concept_id]),
            "predicate": candidate.predicate,
            "object": _ref(concepts_by_id[candidate.object_concept_id]),
            "evidence_refs": [_ref(evidence_by_span[key]) for key in candidate.evidence_span_ids],
        }
        records.append(seal_record(relation))

    for candidate in interpretation.claim_relations:
        relation = _base_record(
            record_id=_stable_id("relation", candidate.relation_id),
            record_type="relation", created_at=timestamp,
            producer_name=interpretation.interpreter_id,
            producer_version=interpretation.interpreter_version,
            source_ref=source_ref,
        )
        relation["payload"] = {
            "subject": _ref(claim_records_by_id[candidate.source_claim_id]),
            "predicate": candidate.relation_kind,
            "object": _ref(claim_records_by_id[candidate.target_claim_id]),
            "scope": candidate.modality,
            "evidence_refs": [_ref(evidence_by_span[key]) for key in candidate.evidence_span_ids],
        }
        records.append(seal_record(relation))

    for node in interpretation.argument_structure.nodes:
        argument_node = _base_record(
            record_id=_stable_id("argument-node", node.node_id),
            record_type="argument_node", created_at=timestamp,
            producer_name=interpretation.interpreter_id,
            producer_version=interpretation.interpreter_version,
            source_ref=source_ref,
        )
        argument_node["payload"] = {
            "claim_ref": _ref(claim_records_by_id[node.claim_id]),
            "roles": list(node.roles),
            "attribution": node.attribution,
            "evidence_refs": [_ref(evidence_by_span[key]) for key in node.evidence_span_ids],
            "status": node.status,
        }
        records.append(seal_record(argument_node))

    for link in interpretation.argument_structure.links:
        argument_link = _base_record(
            record_id=_stable_id("argument-link", link.link_id),
            record_type="argument_link", created_at=timestamp,
            producer_name=interpretation.interpreter_id,
            producer_version=interpretation.interpreter_version,
            source_ref=source_ref,
        )
        argument_link["payload"] = {
            "source_claim_ref": _ref(claim_records_by_id[link.source_claim_id]),
            "target_claim_ref": _ref(claim_records_by_id[link.target_claim_id]),
            "link_kind": link.link_kind,
            "evidence_refs": [_ref(evidence_by_span[key]) for key in link.evidence_span_ids],
            "status": link.status,
        }
        records.append(seal_record(argument_link))

    event = _base_record(
        record_id=_stable_id(
            "learning-event",
            article.observation_id + ":" + interpretation.interpreter_id + ":" +
            interpretation.interpreter_version,
        ),
        record_type="learning_event", created_at=timestamp,
        producer_name="nca.article_projection", producer_version="0.1",
        source_ref=source_ref,
    )
    event["payload"] = {
        "event_type": "EXTRACT",
        "input_digests": [source_object_digest],
        "output_refs": [_ref(record) for record in records[1:]],
        "method": "source_grounded_article_interpretation",
        "method_version": "0.1",
        "model_version": interpretation.interpreter_version,
        "evaluation_status": "PENDING",
    }
    if inference_output_record is not None:
        event["payload"]["result_ref"] = _ref(inference_output_record)
    records.append(seal_record(event))

    validate_record_set(records)
    stored_object_digest = archive.put_object(source_bytes)
    if stored_object_digest != source_object_digest:
        raise ValueError("archive returned an unexpected source object digest")
    if inference_output_bytes is not None:
        stored_inference_digest = archive.put_object(inference_output_bytes)
        if stored_inference_digest != inference_output_record["payload"]["excerpt_digest"]:
            raise ValueError("archive returned an unexpected inference output digest")
    blob_digests = [archive.put_record(record) for record in records]
    return {
        "article_id": article.observation_id,
        "source_record_id": source["record_id"],
        "source_object_digest": source_object_digest,
        "record_count": len(records),
        "record_ids": [record["record_id"] for record in records],
        "record_blob_digests": blob_digests,
        "validation": validate_record_set(records),
        "lifecycle_state": "UNDER_REVIEW",
        "truth_assessment_performed": False,
        "inference_output_digest": (
            inference_output_record["payload"]["excerpt_digest"]
            if inference_output_record is not None else None
        ),
    }
