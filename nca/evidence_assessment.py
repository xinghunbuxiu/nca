"""Qualitative evidence aggregation with explicit dependence groups.

The aggregator never infers independence from repeated records or source names.
The caller must assign a shared dependence_group to observations that may
derive from the same underlying event or testimony.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class EvidencePolarity(str, Enum):
    SUPPORTS = "SUPPORTS"
    REFUTES = "REFUTES"


class EvidenceKind(str, Enum):
    DIRECT_PERCEPTION = "DIRECT_PERCEPTION"
    COMMUNICATION = "COMMUNICATION"
    GESTURE = "GESTURE"
    INFERENCE = "INFERENCE"


class EvidenceStatus(str, Enum):
    INSUFFICIENT = "INSUFFICIENT"
    SUPPORTED = "SUPPORTED"
    REFUTED = "REFUTED"
    CONFLICTED = "CONFLICTED"


@dataclass(frozen=True)
class ClaimEvidence:
    evidence_id: str
    claim_id: str
    source_id: str
    dependence_group: str
    kind: EvidenceKind
    polarity: EvidencePolarity

    def __post_init__(self) -> None:
        for name in ("evidence_id", "claim_id", "source_id", "dependence_group"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.kind, EvidenceKind):
            raise TypeError("kind must be an EvidenceKind")
        if not isinstance(self.polarity, EvidencePolarity):
            raise TypeError("polarity must be an EvidencePolarity")


@dataclass(frozen=True)
class DependenceGroupAssessment:
    dependence_group: str
    status: EvidenceStatus
    evidence_ids: tuple[str, ...]
    source_ids: tuple[str, ...]


@dataclass(frozen=True)
class ClaimAssessment:
    claim_id: str
    status: EvidenceStatus
    supporting_groups: int
    refuting_groups: int
    conflicting_groups: int
    insufficient_groups: int
    groups: tuple[DependenceGroupAssessment, ...]


class EvidenceAggregator:
    """Aggregate evidence by declared independent/dependent provenance groups."""

    def __init__(self, *, minimum_independent_groups: int = 2) -> None:
        if (not isinstance(minimum_independent_groups, int)
                or isinstance(minimum_independent_groups, bool)
                or minimum_independent_groups < 1):
            raise ValueError("minimum_independent_groups must be an integer >= 1")
        self.minimum_independent_groups = minimum_independent_groups
        self._evidence: list[ClaimEvidence] = []
        self._seen_ids: set[str] = set()

    @property
    def evidence(self) -> tuple[ClaimEvidence, ...]:
        return tuple(self._evidence)

    def observe(self, evidence: ClaimEvidence) -> ClaimAssessment:
        if not isinstance(evidence, ClaimEvidence):
            raise TypeError("evidence must be ClaimEvidence")
        if evidence.evidence_id in self._seen_ids:
            raise ValueError(f"duplicate evidence_id: {evidence.evidence_id}")
        self._seen_ids.add(evidence.evidence_id)
        self._evidence.append(evidence)
        return self.assess(evidence.claim_id)

    def assess(self, claim_id: str) -> ClaimAssessment:
        if not isinstance(claim_id, str) or not claim_id.strip():
            raise ValueError("claim_id must be non-empty")
        rows = [item for item in self._evidence if item.claim_id == claim_id]
        grouped: dict[str, list[ClaimEvidence]] = {}
        for item in rows:
            grouped.setdefault(item.dependence_group, []).append(item)

        assessments: list[DependenceGroupAssessment] = []
        for group_id, items in grouped.items():
            polarities = {item.polarity for item in items}
            if len(polarities) > 1:
                status = EvidenceStatus.CONFLICTED
            elif EvidencePolarity.SUPPORTS in polarities:
                status = EvidenceStatus.SUPPORTED
            else:
                status = EvidenceStatus.REFUTED
            assessments.append(DependenceGroupAssessment(
                dependence_group=group_id,
                status=status,
                evidence_ids=tuple(item.evidence_id for item in items),
                source_ids=tuple(sorted({item.source_id for item in items})),
            ))
        assessments.sort(key=lambda item: item.dependence_group)

        supporting = sum(item.status == EvidenceStatus.SUPPORTED for item in assessments)
        refuting = sum(item.status == EvidenceStatus.REFUTED for item in assessments)
        conflicting = sum(item.status == EvidenceStatus.CONFLICTED for item in assessments)
        insufficient = conflicting
        if conflicting or (supporting and refuting):
            status = EvidenceStatus.CONFLICTED
        elif supporting >= self.minimum_independent_groups:
            status = EvidenceStatus.SUPPORTED
        elif refuting >= self.minimum_independent_groups:
            status = EvidenceStatus.REFUTED
        else:
            status = EvidenceStatus.INSUFFICIENT

        return ClaimAssessment(
            claim_id=claim_id,
            status=status,
            supporting_groups=supporting,
            refuting_groups=refuting,
            conflicting_groups=conflicting,
            insufficient_groups=insufficient,
            groups=tuple(assessments),
        )
