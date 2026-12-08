"""Evidence-grounded relations between claims in one article.

This is a structural contract, not a relation classifier. A relation remains
CANDIDATE until separately reviewed; source adjacency never establishes it.
"""
from __future__ import annotations

from dataclasses import dataclass


RELATION_KINDS = frozenset({
    "SUPPORTS",
    "CONTRADICTS",
    "CAUSES",
    "CONDITIONAL_ON",
    "QUALIFIES",
    "ELABORATES",
})
RELATION_MODALITIES = frozenset({"ASSERTED", "PROBABLE", "POSSIBLE", "UNKNOWN"})


@dataclass(frozen=True)
class ClaimRelationCandidate:
    relation_id: str
    source_claim_id: str
    target_claim_id: str
    relation_kind: str
    evidence_span_ids: tuple[str, ...]
    modality: str = "UNKNOWN"
    status: str = "CANDIDATE"

    def validate(self, claim_ids: set[str], evidence_span_ids: set[str]) -> None:
        for name, value in (
            ("relation_id", self.relation_id),
            ("source_claim_id", self.source_claim_id),
            ("target_claim_id", self.target_claim_id),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if self.source_claim_id == self.target_claim_id:
            raise ValueError("claim relation cannot be a self-reference")
        if self.source_claim_id not in claim_ids or self.target_claim_id not in claim_ids:
            raise ValueError("claim relation references an unknown claim")
        if self.relation_kind not in RELATION_KINDS:
            raise ValueError("unsupported claim relation kind")
        if self.modality not in RELATION_MODALITIES:
            raise ValueError("unsupported claim relation modality")
        if self.status != "CANDIDATE":
            raise ValueError("claim relation cannot be promoted during interpretation")
        if not isinstance(self.evidence_span_ids, tuple) or not self.evidence_span_ids:
            raise ValueError("claim relation requires evidence span references")
        if any(not isinstance(item, str) or not item.strip() for item in self.evidence_span_ids):
            raise ValueError("claim relation evidence IDs must be non-empty strings")
        if len(set(self.evidence_span_ids)) != len(self.evidence_span_ids):
            raise ValueError("claim relation evidence IDs must be unique")
        if set(self.evidence_span_ids) - evidence_span_ids:
            raise ValueError("claim relation references an unknown evidence span")


@dataclass(frozen=True)
class ClaimRelationGraph:
    """A validated, article-local set of directed candidate claim relations."""

    relations: tuple[ClaimRelationCandidate, ...]

    def validate(self, claim_ids: set[str], evidence_span_ids: set[str]) -> None:
        if not isinstance(self.relations, tuple):
            raise ValueError("relations must be a tuple")
        seen_ids: set[str] = set()
        seen_edges: set[tuple[str, str, str]] = set()
        for relation in self.relations:
            if not isinstance(relation, ClaimRelationCandidate):
                raise ValueError("relations must contain ClaimRelationCandidate values")
            relation.validate(claim_ids, evidence_span_ids)
            if relation.relation_id in seen_ids:
                raise ValueError("duplicate claim relation ID")
            seen_ids.add(relation.relation_id)
            edge = (
                relation.source_claim_id,
                relation.relation_kind,
                relation.target_claim_id,
            )
            if edge in seen_edges:
                raise ValueError("duplicate directed claim relation")
            seen_edges.add(edge)
