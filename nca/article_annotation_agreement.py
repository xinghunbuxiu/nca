"""Pre-adjudication agreement analysis for two independent article annotations.

Agreement is measured on source-span-aligned labels. It is not a truth metric,
and exact-span alignment intentionally exposes segmentation disagreement
instead of silently treating near-overlapping claims as identical.
"""
from __future__ import annotations

from typing import Any

from nca.article_annotation import (
    ArticleAnnotationError, validate_article_annotation_record,
)
from nca.article_evaluation import FRAME_FIELDS


def _prf(matched: int, predicted: int, reference: int) -> dict[str, Any]:
    precision = matched / predicted if predicted else None
    recall = matched / reference if reference else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and precision + recall
        else (1.0 if precision == recall == 0 else None)
    )
    return {
        "matched": matched,
        "annotator_a_count": reference,
        "annotator_b_count": predicted,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }


def _span_key(spans: list[dict[str, int]]) -> tuple[tuple[int, int], ...]:
    return tuple(sorted((row["start"], row["end"]) for row in spans))


def compare_article_annotations(
    article_text: str,
    annotation_a: dict[str, Any],
    annotation_b: dict[str, Any],
) -> dict[str, Any]:
    """Compare two validated annotations without adjudicating their differences."""
    try:
        a = validate_article_annotation_record(article_text, annotation_a)
        b = validate_article_annotation_record(article_text, annotation_b)
    except ArticleAnnotationError:
        raise
    if a["case_id"] != b["case_id"]:
        raise ArticleAnnotationError("annotations must reference the same case")
    if a["annotator_id"] == b["annotator_id"]:
        raise ArticleAnnotationError("independent annotations require distinct annotator IDs")
    if a["source_sha256"] != b["source_sha256"]:
        raise ArticleAnnotationError("annotations must reference the same source digest")

    claims_a = {_span_key(row["evidence_spans"]): row for row in a["claims"]}
    claims_b = {_span_key(row["evidence_spans"]): row for row in b["claims"]}
    keys_a, keys_b = set(claims_a), set(claims_b)
    aligned = keys_a & keys_b

    field_agreement = {}
    for field in FRAME_FIELDS:
        agreed = sum(claims_a[key]["frame"][field] == claims_b[key]["frame"][field] for key in aligned)
        field_agreement[field] = {
            "agreed": agreed,
            "compared": len(aligned),
            "agreement_rate": agreed / len(aligned) if aligned else None,
        }
    exact_frames = sum(
        all(claims_a[key]["frame"][field] == claims_b[key]["frame"][field] for field in FRAME_FIELDS)
        for key in aligned
    )

    def nodes_by_claim(record: dict[str, Any], claims: dict) -> dict:
        claim_ids = {row["claim_id"]: key for key, row in claims.items()}
        return {
            claim_ids[node["claim_id"]]: node
            for node in record["argument_structure"]["nodes"]
        }

    nodes_a, nodes_b = nodes_by_claim(a, claims_a), nodes_by_claim(b, claims_b)
    role_a = {(key, role) for key, node in nodes_a.items() for role in node["roles"]}
    role_b = {(key, role) for key, node in nodes_b.items() for role in node["roles"]}
    role_agreement = _prf(len(role_a & role_b), len(role_b), len(role_a))
    attribution_compared = set(nodes_a) & set(nodes_b)
    attribution_agreed = sum(
        nodes_a[key]["attribution"] == nodes_b[key]["attribution"]
        for key in attribution_compared
    )

    def link_keys(record: dict[str, Any], claims: dict) -> set:
        claim_ids = {row["claim_id"]: key for key, row in claims.items()}
        return {
            (
                claim_ids[link["source_claim_id"]],
                claim_ids[link["target_claim_id"]],
                link["link_kind"],
                _span_key(link["evidence_spans"]),
            )
            for link in record["argument_structure"]["links"]
        }

    links_a, links_b = link_keys(a, claims_a), link_keys(b, claims_b)
    link_agreement = _prf(len(links_a & links_b), len(links_b), len(links_a))

    return {
        "schema_version": 1,
        "case_id": a["case_id"],
        "source_sha256": a["source_sha256"],
        "annotator_ids": [a["annotator_id"], b["annotator_id"]],
        "claim_span_agreement": _prf(len(aligned), len(keys_b), len(keys_a)),
        "aligned_claim_count": len(aligned),
        "exact_frame_agreement": {
            "agreed": exact_frames,
            "compared": len(aligned),
            "agreement_rate": exact_frames / len(aligned) if aligned else None,
        },
        "frame_field_agreement": field_agreement,
        "argument_role_agreement": role_agreement,
        "argument_attribution_agreement": {
            "agreed": attribution_agreed,
            "compared": len(attribution_compared),
            "agreement_rate": attribution_agreed / len(attribution_compared) if attribution_compared else None,
        },
        "argument_link_agreement": link_agreement,
        "interpretation": "PRE_ADJUDICATION_AGREEMENT_ONLY_NOT_TRUTH_OR_QUALITY",
    }
