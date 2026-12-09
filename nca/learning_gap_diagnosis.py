"""Evidence-backed diagnosis of explicitly declared learning criteria.

This module diagnoses structured task criteria; it does not parse natural
language goals, infer criterion semantics, or generate search questions.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


OUTCOMES = frozenset({"SUPPORTS", "PARTIAL", "CHALLENGES"})
STATUSES = frozenset({"UNKNOWN", "PARTIAL", "SUPPORTED", "CONFLICTED"})


@dataclass(frozen=True)
class SuccessCriterion:
    criterion_id: str
    description: str
    required_independent_sources: int = 1

    def validate(self) -> None:
        _required(self.criterion_id, "criterion_id")
        _required(self.description, "description")
        if type(self.required_independent_sources) is not int or self.required_independent_sources < 1:
            raise ValueError("required_independent_sources must be a positive integer")


@dataclass(frozen=True)
class CriterionAssessment:
    assessment_id: str
    criterion_id: str
    outcome: str
    evidence_ids: tuple[str, ...]

    def validate(self) -> None:
        for field in ("assessment_id", "criterion_id", "outcome"):
            _required(getattr(self, field), field)
        if self.outcome not in OUTCOMES:
            raise ValueError("unsupported assessment outcome")
        if not isinstance(self.evidence_ids, tuple) or not self.evidence_ids:
            raise ValueError("evidence_ids must be a non-empty tuple")
        if any(not isinstance(item, str) or not item.strip() for item in self.evidence_ids):
            raise ValueError("evidence IDs must be non-empty strings")
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("evidence IDs must be unique within an assessment")


@dataclass(frozen=True)
class EvidenceLineage:
    evidence_id: str
    provenance_root: str

    def validate(self) -> None:
        _required(self.evidence_id, "evidence_id")
        _required(self.provenance_root, "provenance_root")


@dataclass(frozen=True)
class CriterionDiagnosis:
    criterion_id: str
    status: str
    assessment_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    independent_provenance_roots: tuple[str, ...]
    gap_reason: str


@dataclass(frozen=True)
class GapDiagnosis:
    task_id: str
    criteria: tuple[CriterionDiagnosis, ...]
    gap_criterion_ids: tuple[str, ...]
    unresolved_criterion_ids: tuple[str, ...]


def diagnose_learning_gaps(
    *,
    task_id: str,
    criteria: Iterable[SuccessCriterion],
    assessments: Iterable[CriterionAssessment],
    evidence_lineage: Iterable[EvidenceLineage],
) -> GapDiagnosis:
    """Classify criteria from explicit assessments and traceable evidence lineage.

    Repeated/derived sources sharing a provenance_root count as one independent
    source. Conflicting support and challenge assessments remain CONFLICTED.
    """
    _required(task_id, "task_id")
    criterion_rows = tuple(criteria)
    assessment_rows = tuple(assessments)
    lineage_rows = tuple(evidence_lineage)
    if not criterion_rows:
        raise ValueError("at least one success criterion is required")

    criterion_by_id = {}
    for item in criterion_rows:
        item.validate()
        if item.criterion_id in criterion_by_id:
            raise ValueError("criterion IDs must be unique")
        criterion_by_id[item.criterion_id] = item

    lineage_by_id = {}
    for item in lineage_rows:
        item.validate()
        if item.evidence_id in lineage_by_id:
            raise ValueError("evidence IDs must be unique")
        lineage_by_id[item.evidence_id] = item

    assessment_ids = set()
    grouped = {key: [] for key in criterion_by_id}
    for item in assessment_rows:
        item.validate()
        if item.assessment_id in assessment_ids:
            raise ValueError("assessment IDs must be unique")
        assessment_ids.add(item.assessment_id)
        if item.criterion_id not in criterion_by_id:
            raise ValueError("assessment references an unknown criterion")
        missing = set(item.evidence_ids) - set(lineage_by_id)
        if missing:
            raise ValueError("assessment references unknown evidence IDs")
        grouped[item.criterion_id].append(item)

    diagnoses = []
    gaps = []
    unresolved = []
    for criterion in criterion_rows:
        rows = grouped[criterion.criterion_id]
        evidence_ids = tuple(sorted({e for row in rows for e in row.evidence_ids}))
        roots = tuple(sorted({lineage_by_id[e].provenance_root for e in evidence_ids}))
        outcomes = {row.outcome for row in rows}
        has_support = "SUPPORTS" in outcomes
        has_challenge = "CHALLENGES" in outcomes
        support_roots = {
            lineage_by_id[e].provenance_root
            for row in rows if row.outcome == "SUPPORTS"
            for e in row.evidence_ids
        }

        if not rows:
            status, reason = "UNKNOWN", "No assessment evidence exists."
        elif has_support and has_challenge:
            status, reason = "CONFLICTED", "Evidence includes both support and challenge."
        elif has_support and len(support_roots) >= criterion.required_independent_sources and "PARTIAL" not in outcomes:
            status, reason = "SUPPORTED", "Independent supporting evidence meets the criterion threshold."
        else:
            status = "PARTIAL"
            if has_support:
                reason = "Supporting evidence exists but independent-source threshold is not met."
            elif has_challenge:
                reason = "Available evidence challenges successful completion."
            else:
                reason = "Evidence indicates incomplete coverage."

        diagnoses.append(CriterionDiagnosis(
            criterion_id=criterion.criterion_id,
            status=status,
            assessment_ids=tuple(row.assessment_id for row in rows),
            evidence_ids=evidence_ids,
            independent_provenance_roots=roots,
            gap_reason=reason,
        ))
        if status != "SUPPORTED":
            gaps.append(criterion.criterion_id)
        if status in {"UNKNOWN", "CONFLICTED"}:
            unresolved.append(criterion.criterion_id)

    return GapDiagnosis(
        task_id=task_id,
        criteria=tuple(diagnoses),
        gap_criterion_ids=tuple(gaps),
        unresolved_criterion_ids=tuple(unresolved),
    )


def _required(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
