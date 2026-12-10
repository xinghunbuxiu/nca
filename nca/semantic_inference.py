"""Model-agnostic structured semantic inference boundary.

The backend proposes ClaimFrames; NCA validates structure and evidence links.
This module does not provide a model, credentials, transport, or truth oracle.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Protocol, runtime_checkable

from nca.cognition import Observation
from nca.article_interpretation import ArticleEvidenceSpan
from nca.claim_frame import ClaimFrame, QuantitativeQualifier
from nca.article_relations import ClaimRelationCandidate, ClaimRelationGraph
from nca.article_argument_structure import ArgumentLink, ArgumentNode, ArgumentStructure


class SemanticInferenceError(RuntimeError):
    """A configured semantic backend failed or returned invalid output."""


class SemanticInferenceUnavailable(SemanticInferenceError):
    """No semantic inference backend is configured."""


@dataclass(frozen=True)
class SemanticInferenceRequest:
    article_id: str
    article_text: str
    evidence_spans: tuple[ArticleEvidenceSpan, ...]
    output_schema_version: int = 1

    @classmethod
    def create(cls, article: Observation, evidence_spans: tuple[ArticleEvidenceSpan, ...]) -> "SemanticInferenceRequest":
        article.validate()
        if not isinstance(evidence_spans, tuple) or not evidence_spans:
            raise ValueError("semantic inference requires a non-empty tuple of evidence spans")
        seen: set[str] = set()
        for span in evidence_spans:
            if not isinstance(span, ArticleEvidenceSpan):
                raise ValueError("evidence_spans must contain ArticleEvidenceSpan values")
            span.validate(article)
            if span.span_id in seen:
                raise ValueError("evidence span IDs must be unique")
            seen.add(span.span_id)
        return cls(article.observation_id, article.content, evidence_spans)


@dataclass(frozen=True)
class SemanticInferenceResult:
    backend_id: str
    backend_version: str
    article_id: str
    frames: tuple[ClaimFrame, ...]
    claim_relations: tuple[ClaimRelationCandidate, ...]
    raw_output_sha256: str
    raw_output: str
    argument_structure: ArgumentStructure = ArgumentStructure()


@runtime_checkable
class StructuredInferenceBackend(Protocol):
    """Replaceable model/provider boundary. Implementations return JSON text."""

    backend_id: str
    backend_version: str

    def infer(self, request: SemanticInferenceRequest) -> str:
        """Return JSON text conforming to the NCA ClaimFrame response contract."""
        ...


def _reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise SemanticInferenceError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str):
    raise SemanticInferenceError(f"non-finite JSON number is not permitted: {value}")


def _object(value, name: str, required: set[str], optional: set[str] | None = None) -> dict:
    if not isinstance(value, dict):
        raise SemanticInferenceError(f"{name} must be a JSON object")
    optional = optional or set()
    missing = required - value.keys()
    extra = value.keys() - required - optional
    if missing:
        raise SemanticInferenceError(f"{name} missing fields: {', '.join(sorted(missing))}")
    if extra:
        raise SemanticInferenceError(f"{name} has unknown fields: {', '.join(sorted(extra))}")
    return value


def _string(value, name: str, nullable: bool = False):
    if nullable and value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        suffix = " or null" if nullable else ""
        raise SemanticInferenceError(f"{name} must be a non-empty string{suffix}")
    return value


def _string_tuple(value, name: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise SemanticInferenceError(f"{name} must be a JSON array")
    if any(not isinstance(item, str) or not item.strip() for item in value):
        raise SemanticInferenceError(f"{name} must contain non-empty strings")
    if len(value) != len(set(value)):
        raise SemanticInferenceError(f"{name} must not contain duplicates")
    return tuple(value)


def decode_semantic_response_with_argument_structure(raw_output: str, known_evidence_span_ids: set[str]):
    """Decode frames, claim relations, and evidence-grounded argument structure."""
    if not isinstance(raw_output, str) or not raw_output.strip():
        raise SemanticInferenceError("backend output must be non-empty JSON text")
    try:
        payload = json.loads(raw_output, object_pairs_hook=_reject_duplicate_keys, parse_constant=_reject_constant)
    except SemanticInferenceError:
        raise
    except (json.JSONDecodeError, TypeError) as exc:
        raise SemanticInferenceError("backend output is not valid JSON") from exc

    payload = _object(payload, "response", {"schema_version", "claim_frames"}, {"claim_relations", "argument_structure"})
    if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        raise SemanticInferenceError("unsupported semantic response schema_version")
    if not isinstance(payload["claim_frames"], list):
        raise SemanticInferenceError("claim_frames must be a JSON array")

    frames = []
    seen_claim_ids: set[str] = set()
    frame_fields = {
        "claim_id", "subject", "predicate", "object", "polarity", "modality",
        "conditions", "population_scope", "temporal_scope", "quantitative_qualifiers",
        "relation_kind", "evidence_span_ids",
    }
    for index, item in enumerate(payload["claim_frames"]):
        item = _object(item, f"claim_frames[{index}]", frame_fields, {"unresolved_questions"})
        claim_id = _string(item["claim_id"], f"claim_frames[{index}].claim_id")
        if claim_id in seen_claim_ids:
            raise SemanticInferenceError(f"duplicate claim_id: {claim_id}")
        seen_claim_ids.add(claim_id)
        qualifiers = item["quantitative_qualifiers"]
        if not isinstance(qualifiers, list):
            raise SemanticInferenceError("quantitative_qualifiers must be a JSON array")
        parsed_qualifiers = []
        for q_index, qualifier in enumerate(qualifiers):
            qualifier = _object(qualifier, f"quantitative_qualifiers[{q_index}]", {"value", "comparator"}, {"unit"})
            parsed_qualifiers.append(QuantitativeQualifier(
                value=_string(qualifier["value"], "quantitative qualifier value"),
                comparator=qualifier["comparator"],
                unit=_string(qualifier.get("unit"), "quantitative qualifier unit", nullable=True),
            ))
        frame = ClaimFrame(
            claim_id=claim_id,
            subject=_string(item["subject"], "subject", nullable=True),
            predicate=_string(item["predicate"], "predicate", nullable=True),
            object=_string(item["object"], "object", nullable=True),
            polarity=item["polarity"],
            modality=item["modality"],
            conditions=_string_tuple(item["conditions"], "conditions"),
            population_scope=_string(item["population_scope"], "population_scope", nullable=True),
            temporal_scope=_string(item["temporal_scope"], "temporal_scope", nullable=True),
            quantitative_qualifiers=tuple(parsed_qualifiers),
            relation_kind=item["relation_kind"],
            evidence_span_ids=_string_tuple(item["evidence_span_ids"], "evidence_span_ids"),
            unresolved_questions=_string_tuple(item.get("unresolved_questions", []), "unresolved_questions"),
        )
        try:
            frame.validate(known_evidence_span_ids)
        except (TypeError, ValueError) as exc:
            raise SemanticInferenceError(f"invalid ClaimFrame {claim_id}: {exc}") from exc
        frames.append(frame)
    relations = []
    claim_ids = {frame.claim_id for frame in frames}
    raw_relations = payload.get("claim_relations", [])
    if not isinstance(raw_relations, list):
        raise SemanticInferenceError("claim_relations must be a JSON array")
    for index, item in enumerate(raw_relations):
        item = _object(
            item, f"claim_relations[{index}]",
            {"relation_id", "source_claim_id", "target_claim_id", "relation_kind",
             "evidence_span_ids", "modality"},
        )
        try:
            relation = ClaimRelationCandidate(
                relation_id=_string(item["relation_id"], "relation_id"),
                source_claim_id=_string(item["source_claim_id"], "source_claim_id"),
                target_claim_id=_string(item["target_claim_id"], "target_claim_id"),
                relation_kind=_string(item["relation_kind"], "relation_kind"),
                evidence_span_ids=_string_tuple(item["evidence_span_ids"], "relation evidence_span_ids"),
                modality=_string(item["modality"], "relation modality"),
            )
            relation.validate(claim_ids, known_evidence_span_ids)
        except (TypeError, ValueError) as exc:
            raise SemanticInferenceError(f"invalid claim relation at index {index}: {exc}") from exc
        relations.append(relation)
    try:
        ClaimRelationGraph(tuple(relations)).validate(claim_ids, known_evidence_span_ids)
    except (TypeError, ValueError) as exc:
        raise SemanticInferenceError(f"invalid claim relation graph: {exc}") from exc

    raw_graph = _object(payload.get("argument_structure", {}), "argument_structure", set(), {"nodes", "links"})
    raw_nodes, raw_links = raw_graph.get("nodes", []), raw_graph.get("links", [])
    if not isinstance(raw_nodes, list) or not isinstance(raw_links, list):
        raise SemanticInferenceError("argument_structure nodes and links must be JSON arrays")
    nodes = []
    for index, item in enumerate(raw_nodes):
        item = _object(item, f"argument_structure.nodes[{index}]", {"node_id", "claim_id", "roles", "evidence_span_ids"}, {"attribution"})
        try:
            node = ArgumentNode(_string(item["node_id"], "argument node_id"), _string(item["claim_id"], "argument claim_id"), _string_tuple(item["roles"], "argument roles"), _string_tuple(item["evidence_span_ids"], "argument node evidence"), _string(item.get("attribution", "UNRESOLVED"), "argument attribution"))
            node.validate(claim_ids, known_evidence_span_ids)
        except (TypeError, ValueError) as exc:
            raise SemanticInferenceError(f"invalid argument node at index {index}: {exc}") from exc
        nodes.append(node)
    node_claim_ids = {node.claim_id for node in nodes}
    links = []
    for index, item in enumerate(raw_links):
        item = _object(item, f"argument_structure.links[{index}]", {"link_id", "source_claim_id", "target_claim_id", "link_kind", "evidence_span_ids"})
        try:
            link = ArgumentLink(_string(item["link_id"], "argument link_id"), _string(item["source_claim_id"], "argument source_claim_id"), _string(item["target_claim_id"], "argument target_claim_id"), _string(item["link_kind"], "argument link_kind"), _string_tuple(item["evidence_span_ids"], "argument link evidence"))
            link.validate(node_claim_ids, known_evidence_span_ids)
        except (TypeError, ValueError) as exc:
            raise SemanticInferenceError(f"invalid argument link at index {index}: {exc}") from exc
        links.append(link)
    argument_structure = ArgumentStructure(tuple(nodes), tuple(links))
    try:
        argument_structure.validate(claim_ids, known_evidence_span_ids)
    except (TypeError, ValueError) as exc:
        raise SemanticInferenceError(f"invalid argument structure: {exc}") from exc
    return tuple(frames), tuple(relations), argument_structure


def decode_semantic_response(raw_output: str, known_evidence_span_ids: set[str]):
    """Backward-compatible decoder for frames and generic claim relations."""
    frames, relations, _ = decode_semantic_response_with_argument_structure(raw_output, known_evidence_span_ids)
    return frames, relations


def decode_claim_frames(raw_output: str, known_evidence_span_ids: set[str]) -> tuple[ClaimFrame, ...]:
    """Backward-compatible ClaimFrame-only decoder."""
    frames, _ = decode_semantic_response(raw_output, known_evidence_span_ids)
    return frames


def run_semantic_inference(article: Observation, evidence_spans: tuple[ArticleEvidenceSpan, ...],
                           backend: StructuredInferenceBackend | None) -> SemanticInferenceResult:
    """Invoke one explicit backend and validate its source-grounded frame proposals."""
    if backend is None:
        raise SemanticInferenceUnavailable("no structured semantic inference backend is configured")
    if not isinstance(backend, StructuredInferenceBackend):
        raise TypeError("backend must implement StructuredInferenceBackend")
    request = SemanticInferenceRequest.create(article, evidence_spans)
    try:
        raw_output = backend.infer(request)
    except Exception as exc:
        raise SemanticInferenceError(f"semantic backend {backend.backend_id} failed") from exc
    frames, claim_relations, argument_structure = decode_semantic_response_with_argument_structure(raw_output, {span.span_id for span in request.evidence_spans})
    return SemanticInferenceResult(
        backend_id=_string(backend.backend_id, "backend_id"),
        backend_version=_string(backend.backend_version, "backend_version"),
        article_id=article.observation_id,
        frames=frames,
        claim_relations=claim_relations,
        raw_output_sha256=hashlib.sha256(raw_output.encode("utf-8")).hexdigest(),
        raw_output=raw_output,
        argument_structure=argument_structure,
    )

def interpret_article_with_backend(
    article: Observation,
    evidence_spans: tuple[ArticleEvidenceSpan, ...],
    backend: StructuredInferenceBackend | None,
):
    """Build a validated ArticleInterpretation directly from semantic backend frames.

    Claim text is the exact source excerpt(s) cited by each frame, not a
    model-generated paraphrase. Concept and relation extraction are deliberately
    left empty until their own evidence-grounded contracts are implemented.
    Returns both the interpretation and inference audit result.
    """
    from nca.article_interpretation import ArticleInterpretation, ClaimCandidate

    inference = run_semantic_inference(article, evidence_spans, backend)
    span_by_id = {span.span_id: span for span in evidence_spans}
    claims = tuple(
        ClaimCandidate(
            claim_id=frame.claim_id,
            text=" ".join(span_by_id[span_id].text for span_id in frame.evidence_span_ids),
            claim_kind="semantic_frame",
            concept_ids=(),
            evidence_span_ids=frame.evidence_span_ids,
            semantic_frame=frame,
            attribution="INTERPRETER_INFERRED",
        )
        for frame in inference.frames
    )
    interpretation = ArticleInterpretation(
        article_id=article.observation_id,
        interpreter_id=inference.backend_id,
        interpreter_version=inference.backend_version,
        spans=evidence_spans,
        concepts=(),
        claims=claims,
        relations=(),
        claim_relations=inference.claim_relations,
        argument_structure=inference.argument_structure,
    )
    interpretation.validate(article)
    return interpretation, inference
