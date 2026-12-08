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
    language: str = "und",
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

    for candidate in interpretation.claims:
        refs = [_ref(evidence_by_span[key]) for key in candidate.evidence_span_ids]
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
            "claim_kind": "SOURCE_ASSERTION",
            "scope": f"source:{article.observation_id}",
            "qualifiers": {
                "interpreter_claim_kind": candidate.claim_kind,
                "concept_refs": [_ref(concepts_by_id[key]) for key in candidate.concept_ids],
                **({"semantic_frame": candidate.semantic_frame.to_dict()} if candidate.semantic_frame is not None else {}),
            },
            "supporting_evidence": refs,
            "evaluation_method": "pending_evidence_assessment",
        }
        records.append(seal_record(claim))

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
    records.append(seal_record(event))

    validate_record_set(records)
    stored_object_digest = archive.put_object(source_bytes)
    if stored_object_digest != source_object_digest:
        raise ValueError("archive returned an unexpected source object digest")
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
    }
