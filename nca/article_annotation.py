"""Validation for independently produced, source-bound article annotations.

This module validates annotation structure and provenance. It does not decide
whether a claim or argument interpretation is semantically correct.
"""
from __future__ import annotations

import hashlib
from typing import Any

from nca.article_argument_structure import (
    ARGUMENT_ATTRIBUTIONS, ARGUMENT_LINK_KINDS, ARGUMENT_ROLES,
)
from nca.article_evaluation import FRAME_FIELDS


class ArticleAnnotationError(ValueError):
    pass


def _non_empty_string(value: Any, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ArticleAnnotationError(f"{field} must be a non-empty string")


def _evidence_spans(value: Any, article_text: str, field: str) -> list[dict[str, int]]:
    if not isinstance(value, list) or not value:
        raise ArticleAnnotationError(f"{field} requires at least one evidence span")
    normalized = []
    seen = set()
    for index, span in enumerate(value):
        if not isinstance(span, dict) or set(span) != {"start", "end"}:
            raise ArticleAnnotationError(f"{field} span {index} has invalid shape")
        start, end = span["start"], span["end"]
        if type(start) is not int or type(end) is not int or start < 0 or end <= start or end > len(article_text):
            raise ArticleAnnotationError(f"{field} span {index} is outside source or has invalid offsets")
        if (start, end) in seen:
            raise ArticleAnnotationError(f"{field} contains a duplicate evidence span")
        seen.add((start, end))
        normalized.append({"start": start, "end": end})
    return normalized


def validate_article_annotation_record(
    article_text: str,
    record: dict[str, Any],
) -> dict[str, Any]:
    """Validate one annotator's immutable source-bound record.

    Offsets are Python Unicode code-point indices with half-open intervals.
    The returned value is a normalized copy; the input object is not mutated.
    """
    if not isinstance(article_text, str) or not article_text.strip():
        raise ArticleAnnotationError("article_text must be a non-empty string")
    required = {
        "schema_version", "case_id", "source_sha256", "annotator_id",
        "claims", "argument_structure",
    }
    if not isinstance(record, dict) or set(record) != required:
        raise ArticleAnnotationError("annotation record has invalid top-level shape")
    if type(record["schema_version"]) is not int or record["schema_version"] != 1:
        raise ArticleAnnotationError("unsupported annotation schema version")
    for field in ("case_id", "annotator_id"):
        _non_empty_string(record[field], field)
    digest = hashlib.sha256(article_text.encode("utf-8")).hexdigest()
    if record["source_sha256"] != digest:
        raise ArticleAnnotationError("annotation source SHA-256 does not match article")

    raw_claims = record["claims"]
    if not isinstance(raw_claims, list):
        raise ArticleAnnotationError("claims must be a list")
    claims, claim_ids = [], set()
    for index, claim in enumerate(raw_claims):
        if not isinstance(claim, dict) or set(claim) != {"claim_id", "frame", "evidence_spans"}:
            raise ArticleAnnotationError(f"claim {index} has invalid shape")
        claim_id = claim["claim_id"]
        _non_empty_string(claim_id, f"claim {index} claim_id")
        if claim_id in claim_ids:
            raise ArticleAnnotationError("claim IDs must be unique")
        frame = claim["frame"]
        if not isinstance(frame, dict) or set(frame) != set(FRAME_FIELDS):
            raise ArticleAnnotationError(f"claim {claim_id} frame fields are invalid")
        spans = _evidence_spans(claim["evidence_spans"], article_text, f"claim {claim_id}")
        claim_ids.add(claim_id)
        claims.append({"claim_id": claim_id, "frame": dict(frame), "evidence_spans": spans})

    raw_graph = record["argument_structure"]
    if not isinstance(raw_graph, dict) or set(raw_graph) != {"nodes", "links"}:
        raise ArticleAnnotationError("argument_structure must contain nodes and links")
    if not isinstance(raw_graph["nodes"], list) or not isinstance(raw_graph["links"], list):
        raise ArticleAnnotationError("argument nodes and links must be lists")

    nodes, node_claim_ids, node_ids = [], set(), set()
    for index, node in enumerate(raw_graph["nodes"]):
        required_node = {"node_id", "claim_id", "roles", "attribution", "evidence_spans"}
        if not isinstance(node, dict) or set(node) != required_node:
            raise ArticleAnnotationError(f"argument node {index} has invalid shape")
        node_id, claim_id = node["node_id"], node["claim_id"]
        _non_empty_string(node_id, f"argument node {index} node_id")
        if node_id in node_ids:
            raise ArticleAnnotationError("argument node IDs must be unique")
        _non_empty_string(claim_id, f"argument node {index} claim_id")
        if claim_id not in claim_ids or claim_id in node_claim_ids:
            raise ArticleAnnotationError("argument node has unknown or duplicate claim")
        roles = node["roles"]
        if not isinstance(roles, list) or not roles or any(not isinstance(role, str) or role not in ARGUMENT_ROLES for role in roles):
            raise ArticleAnnotationError("argument node roles are invalid")
        if len(set(roles)) != len(roles) or ("UNRESOLVED" in roles and len(roles) != 1):
            raise ArticleAnnotationError("argument node roles are duplicated or ambiguous")
        attribution = node["attribution"]
        if not isinstance(attribution, str) or attribution not in ARGUMENT_ATTRIBUTIONS:
            raise ArticleAnnotationError("argument node attribution is invalid")
        spans = _evidence_spans(node["evidence_spans"], article_text, f"argument node {node_id}")
        nodes.append({"node_id": node_id, "claim_id": claim_id, "roles": list(roles),
                      "attribution": attribution, "evidence_spans": spans})
        node_ids.add(node_id)
        node_claim_ids.add(claim_id)

    links, link_ids, edges = [], set(), set()
    for index, link in enumerate(raw_graph["links"]):
        required_link = {"link_id", "source_claim_id", "target_claim_id", "link_kind", "evidence_spans"}
        if not isinstance(link, dict) or set(link) != required_link:
            raise ArticleAnnotationError(f"argument link {index} has invalid shape")
        link_id = link["link_id"]
        source, target, kind = link["source_claim_id"], link["target_claim_id"], link["link_kind"]
        _non_empty_string(source, f"argument link {index} source_claim_id")
        _non_empty_string(target, f"argument link {index} target_claim_id")
        _non_empty_string(link_id, f"argument link {index} link_id")
        if link_id in link_ids:
            raise ArticleAnnotationError("argument link IDs must be unique")
        if source not in node_claim_ids or target not in node_claim_ids or source == target:
            raise ArticleAnnotationError("argument link has unresolved or identical endpoints")
        if not isinstance(kind, str) or kind not in ARGUMENT_LINK_KINDS:
            raise ArticleAnnotationError("argument link kind is invalid")
        edge = (source, kind, target)
        if edge in edges:
            raise ArticleAnnotationError("duplicate directed argument link")
        spans = _evidence_spans(link["evidence_spans"], article_text, f"argument link {link_id}")
        links.append({"link_id": link_id, "source_claim_id": source,
                      "target_claim_id": target, "link_kind": kind, "evidence_spans": spans})
        link_ids.add(link_id)
        edges.add(edge)

    return {
        "schema_version": 1,
        "case_id": record["case_id"],
        "source_sha256": digest,
        "annotator_id": record["annotator_id"],
        "claims": claims,
        "argument_structure": {"nodes": nodes, "links": links},
    }
