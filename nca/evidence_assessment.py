"""Conservative aggregation using event-origin provenance, not caller labels."""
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
    USER_REPORT = "USER_REPORT"
    EXTERNAL_MATERIAL = "EXTERNAL_MATERIAL"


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
    origin_event_ids: tuple[str, ...]
    kind: EvidenceKind
    polarity: EvidencePolarity

    def __post_init__(self) -> None:
        for name in ("evidence_id", "claim_id", "source_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.origin_event_ids, tuple):
            raise TypeError("origin_event_ids must be a tuple")
        if any(not isinstance(item, str) or not item.strip() for item in self.origin_event_ids):
            raise ValueError("origin event IDs must be non-empty strings")
        if len(self.origin_event_ids) != len(set(self.origin_event_ids)):
            raise ValueError("origin event IDs must be unique")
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
    origin_event_ids: tuple[str, ...]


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
    """Merge evidence whose origin sets overlap; unknown origins never count."""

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
        known = [item for item in rows if item.origin_event_ids]
        unknown = [item for item in rows if not item.origin_event_ids]

        # Connected components over intersecting origin sets. This correctly
        # merges partially overlapping multi-origin reports (A,B) and (B,C).
        components: list[list[ClaimEvidence]] = []
        component_origins: list[set[str]] = []
        for item in known:
            origins = set(item.origin_event_ids)
            matches = [i for i, existing in enumerate(component_origins) if origins & existing]
            if not matches:
                components.append([item])
                component_origins.append(origins)
                continue
            first = matches[0]
            components[first].append(item)
            component_origins[first].update(origins)
            for index in reversed(matches[1:]):
                components[first].extend(components.pop(index))
                component_origins[first].update(component_origins.pop(index))

        assessments: list[DependenceGroupAssessment] = []
        for origins, items in zip(component_origins, components):
            polarities = {item.polarity for item in items}
            status = (EvidenceStatus.CONFLICTED if len(polarities) > 1 else
                      EvidenceStatus.SUPPORTED if EvidencePolarity.SUPPORTS in polarities else
                      EvidenceStatus.REFUTED)
            assessments.append(DependenceGroupAssessment(
                dependence_group="origins:" + ",".join(sorted(origins)),
                status=status,
                evidence_ids=tuple(item.evidence_id for item in items),
                source_ids=tuple(sorted({item.source_id for item in items})),
                origin_event_ids=tuple(sorted(origins)),
            ))
        if unknown:
            assessments.append(DependenceGroupAssessment(
                dependence_group="unknown-provenance",
                status=EvidenceStatus.INSUFFICIENT,
                evidence_ids=tuple(item.evidence_id for item in unknown),
                source_ids=tuple(sorted({item.source_id for item in unknown})),
                origin_event_ids=(),
            ))
        assessments.sort(key=lambda item: item.dependence_group)

        supporting = sum(item.status == EvidenceStatus.SUPPORTED for item in assessments)
        refuting = sum(item.status == EvidenceStatus.REFUTED for item in assessments)
        conflicting = sum(item.status == EvidenceStatus.CONFLICTED for item in assessments)
        insufficient = sum(item.status == EvidenceStatus.INSUFFICIENT for item in assessments) + conflicting
        if conflicting or (supporting and refuting):
            status = EvidenceStatus.CONFLICTED
        elif supporting >= self.minimum_independent_groups:
            status = EvidenceStatus.SUPPORTED
        elif refuting >= self.minimum_independent_groups:
            status = EvidenceStatus.REFUTED
        else:
            status = EvidenceStatus.INSUFFICIENT
        return ClaimAssessment(claim_id, status, supporting, refuting, conflicting, insufficient, tuple(assessments))
