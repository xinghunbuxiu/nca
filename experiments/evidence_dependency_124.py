"""Prototype 124: distinguish evidence dependence from explicitly supported independence."""
from __future__ import annotations
from dataclasses import dataclass
from itertools import combinations
from typing import Iterable

@dataclass(frozen=True)
class EvidenceRecord:
    evidence_id: str
    outcome: str
    source_id: str
    event_id: str
    environment_id: str
    shared_cause_ids: tuple[str, ...] = ()
    depends_on_ids: tuple[str, ...] = ()
    independent_of_ids: tuple[str, ...] = ()

    def __post_init__(self):
        for name in ("evidence_id", "outcome", "source_id", "event_id", "environment_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        for name in ("shared_cause_ids", "depends_on_ids", "independent_of_ids"):
            values = getattr(self, name)
            if not isinstance(values, tuple):
                raise TypeError(f"{name} must be a tuple")
            if any(not isinstance(x, str) or not x.strip() for x in values):
                raise ValueError(f"{name} must contain non-empty strings")
            if len(set(values)) != len(values):
                raise ValueError(f"{name} must not contain duplicates")
        if self.evidence_id in self.depends_on_ids or self.evidence_id in self.independent_of_ids:
            raise ValueError("evidence cannot reference itself")

@dataclass(frozen=True)
class EvidencePairAssessment:
    left_id: str
    right_id: str
    relation: str
    dependency_reasons: tuple[str, ...]
    outcomes_match: bool
    interpretation: str

@dataclass(frozen=True)
class EvidenceDependencyReport:
    evidence_count: int
    dependent_pair_count: int
    explicitly_independent_pair_count: int
    unknown_dependency_pair_count: int
    assessments: tuple[EvidencePairAssessment, ...]

def assess_evidence_dependencies(records: Iterable[EvidenceRecord]) -> EvidenceDependencyReport:
    """Assess pairs only; absent dependency evidence is not proof of independence."""
    rows = tuple(records)
    if not rows:
        raise ValueError("at least one evidence record is required")
    if any(not isinstance(row, EvidenceRecord) for row in rows):
        raise TypeError("records must contain EvidenceRecord values")
    by_id = {row.evidence_id: row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError("evidence IDs must be unique")
    for row in rows:
        unknown = (set(row.depends_on_ids) | set(row.independent_of_ids)) - set(by_id)
        if unknown:
            raise ValueError(f"references unknown evidence IDs: {sorted(unknown)}")
        if set(row.depends_on_ids) & set(row.independent_of_ids):
            raise ValueError("a pair cannot be both dependent and independent")
    assessments = []
    for left, right in combinations(rows, 2):
        reasons = []
        if left.event_id == right.event_id:
            reasons.append("same_event")
        if left.source_id == right.source_id:
            reasons.append("same_source")
        if left.environment_id == right.environment_id:
            reasons.append("same_environment")
        if set(left.shared_cause_ids) & set(right.shared_cause_ids):
            reasons.append("shared_cause")
        if right.evidence_id in left.depends_on_ids or left.evidence_id in right.depends_on_ids:
            reasons.append("declared_dependency")
        reciprocal_independence = (
            right.evidence_id in left.independent_of_ids
            and left.evidence_id in right.independent_of_ids
        )
        one_sided_independence = (
            right.evidence_id in left.independent_of_ids
            or left.evidence_id in right.independent_of_ids
        )
        if reasons:
            relation = "dependent"
            interpretation = "At least one recorded common source, event, environment, cause, or direct dependency links these records."
        elif reciprocal_independence and not one_sided_independence:
            relation = "explicitly_independent"
            interpretation = "Both records explicitly declare pairwise independence and no recorded dependency indicator conflicts."
        else:
            relation = "unknown_dependency"
            interpretation = "No dependency was identified, but independence was not mutually established."
        assessments.append(EvidencePairAssessment(
            left.evidence_id, right.evidence_id, relation, tuple(reasons),
            left.outcome == right.outcome, interpretation
        ))
    return EvidenceDependencyReport(
        len(rows),
        sum(x.relation == "dependent" for x in assessments),
        sum(x.relation == "explicitly_independent" for x in assessments),
        sum(x.relation == "unknown_dependency" for x in assessments),
        tuple(assessments),
    )

def run_experiment():
    return assess_evidence_dependencies((
        EvidenceRecord("e1", "supports", "sensor-A", "event-1", "room-1", ("power-outage",)),
        EvidenceRecord("e2", "supports", "sensor-B", "event-2", "room-2", ("power-outage",)),
        EvidenceRecord("e3", "supports", "sensor-C", "event-3", "room-3", independent_of_ids=("e4",)),
        EvidenceRecord("e4", "refutes", "sensor-D", "event-4", "room-4", independent_of_ids=("e3",)),
    ))

if __name__ == "__main__":
    from dataclasses import asdict
    import json
    print(json.dumps(asdict(run_experiment()), ensure_ascii=False, indent=2))
