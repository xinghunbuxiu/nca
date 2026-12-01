"""Evidence lineage and conservative origin-diversity analysis.

This module traces declared copy/derivation links. It does not prove that
sources are honest or that two unlinked observations are truly independent.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


KINDS = frozenset({"OBSERVATION", "COPY", "DERIVATION", "UNKNOWN"})


class LineageError(ValueError):
    """Raised when an evidence lineage graph is malformed."""


@dataclass(frozen=True)
class EvidenceRecord:
    evidence_id: str
    source_id: str
    claim_id: str
    kind: str
    parent_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class IndependenceReport:
    claim_id: str
    status: str
    evidence_count: int
    publisher_count: int
    origin_source_count: int
    origin_sources: tuple[str, ...]
    unknown_lineage_count: int
    independence_proven: bool
    explanation: str


def validate_lineage(records: Iterable[EvidenceRecord]) -> dict[str, EvidenceRecord]:
    """Validate IDs, edge semantics, references, and acyclicity."""
    items = list(records)
    by_id: dict[str, EvidenceRecord] = {}
    for item in items:
        if not item.evidence_id.strip() or not item.source_id.strip() or not item.claim_id.strip():
            raise LineageError("evidence_id, source_id, and claim_id must be non-empty")
        if item.evidence_id in by_id:
            raise LineageError(f"duplicate evidence_id: {item.evidence_id}")
        if item.kind not in KINDS:
            raise LineageError(f"unsupported evidence kind: {item.kind}")
        if len(set(item.parent_ids)) != len(item.parent_ids):
            raise LineageError(f"duplicate parent reference in {item.evidence_id}")
        if item.evidence_id in item.parent_ids:
            raise LineageError(f"self-reference in {item.evidence_id}")
        if item.kind in {"OBSERVATION", "UNKNOWN"} and item.parent_ids:
            raise LineageError(f"{item.kind} cannot have parents: {item.evidence_id}")
        if item.kind in {"COPY", "DERIVATION"} and not item.parent_ids:
            raise LineageError(f"{item.kind} requires at least one parent: {item.evidence_id}")
        by_id[item.evidence_id] = item

    for item in items:
        for parent_id in item.parent_ids:
            if parent_id not in by_id:
                raise LineageError(f"missing parent {parent_id} referenced by {item.evidence_id}")
            parent = by_id[parent_id]
            if item.kind == "COPY" and parent.claim_id != item.claim_id:
                raise LineageError(
                    f"COPY claim mismatch: {item.evidence_id} copies {parent_id}"
                )

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(evidence_id: str) -> None:
        if evidence_id in visiting:
            raise LineageError(f"cycle detected at {evidence_id}")
        if evidence_id in visited:
            return
        visiting.add(evidence_id)
        for parent_id in by_id[evidence_id].parent_ids:
            visit(parent_id)
        visiting.remove(evidence_id)
        visited.add(evidence_id)

    for evidence_id in by_id:
        visit(evidence_id)
    return by_id


def analyze_claim(records: Iterable[EvidenceRecord], claim_id: str) -> IndependenceReport:
    """Trace declared origins without treating unknown ancestry as independence.

    OBSERVATION is a source-declared root. UNKNOWN means ancestry was not
    supplied or cannot be established. COPY and DERIVATION inherit roots and
    unknown ancestry from their parents. Source IDs are deduplicated.
    """
    if not claim_id.strip():
        raise ValueError("claim_id must be non-empty")
    by_id = validate_lineage(records)
    targets = [item for item in by_id.values() if item.claim_id == claim_id]
    if not targets:
        return IndependenceReport(
            claim_id, "NO_EVIDENCE", 0, 0, 0, (), 0, False,
            "no evidence records were supplied for this claim",
        )

    memo: dict[str, tuple[frozenset[str], bool]] = {}

    def ancestry(evidence_id: str) -> tuple[frozenset[str], bool]:
        if evidence_id in memo:
            return memo[evidence_id]
        item = by_id[evidence_id]
        if item.kind == "OBSERVATION":
            result = (frozenset({item.source_id}), False)
        elif item.kind == "UNKNOWN":
            result = (frozenset(), True)
        else:
            parent_results = [ancestry(parent_id) for parent_id in item.parent_ids]
            roots = frozenset().union(*(value[0] for value in parent_results))
            incomplete = any(value[1] for value in parent_results)
            result = (roots, incomplete)
        memo[evidence_id] = result
        return result

    target_ancestry = [ancestry(item.evidence_id) for item in targets]
    origin_sources = tuple(sorted(frozenset().union(*(value[0] for value in target_ancestry))))
    publishers = tuple(sorted({item.source_id for item in targets}))
    unknown_count = sum(1 for _, incomplete in target_ancestry if incomplete)
    count = len(origin_sources)
    if unknown_count:
        status = "INCOMPLETE_LINEAGE"
    elif count == 0:
        status = "NO_ORIGIN"
    elif count == 1:
        status = "SINGLE_ORIGIN"
    else:
        status = "MULTIPLE_DECLARED_ORIGINS"

    return IndependenceReport(
        claim_id=claim_id,
        status=status,
        evidence_count=len(targets),
        publisher_count=len(publishers),
        origin_source_count=count,
        origin_sources=origin_sources,
        unknown_lineage_count=unknown_count,
        independence_proven=False,
        explanation=(
            "origin diversity follows declared lineage only; unknown ancestry is not "
            "counted as a new origin, and signatures cannot prove independent observation"
        ),
    )
