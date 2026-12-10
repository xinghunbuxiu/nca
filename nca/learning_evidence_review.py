"""Bridge evidence evaluation and claim adjudication into learning-gap assessments.

The action executor supplies evidence candidates only. Explicit evaluator and
adjudicator policies assess each criterion; their outputs remain policy
judgments, not truth certificates.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable

from nca.claim_adjudication import assess_evidence, adjudicate_claim
from nca.evidence_provenance import group_evidence_provenance
from nca.learning_gap_diagnosis import CriterionAssessment, EvidenceLineage


@dataclass(frozen=True)
class CriterionEvidenceBundle:
    criterion_id: str
    claim: dict[str, Any]
    evidence: tuple[dict[str, Any], ...]


@dataclass(frozen=True)
class CriterionEvidenceReview:
    assessment: CriterionAssessment
    evidence_lineage: tuple[EvidenceLineage, ...]
    adjudication: dict[str, Any]


def review_learning_evidence(
    *,
    bundles: Iterable[CriterionEvidenceBundle],
    evaluator: Callable[[dict, dict], dict],
    evaluator_id: str,
    evaluator_version: str,
    adjudicator: Callable[[dict, list, dict], dict],
    policy_id: str,
    policy_version: str,
) -> tuple[CriterionEvidenceReview, ...]:
    """Assess evidence and adjudicate claims before producing criterion outcomes."""
    rows = tuple(bundles)
    if not rows:
        raise ValueError("at least one criterion evidence bundle is required")
    criterion_ids = [row.criterion_id for row in rows]
    if any(not isinstance(item, str) or not item.strip() for item in criterion_ids):
        raise ValueError("criterion IDs must be non-empty")
    if len(criterion_ids) != len(set(criterion_ids)):
        raise ValueError("criterion evidence bundles must have unique criterion IDs")

    all_evidence: list[dict[str, Any]] = []
    evidence_owner: dict[str, str] = {}
    for row in rows:
        if not isinstance(row.claim, dict) or not row.claim:
            raise ValueError("each criterion bundle requires a claim object")
        if not isinstance(row.evidence, tuple) or not row.evidence:
            raise ValueError("each criterion bundle requires evidence")
        for item in row.evidence:
            if not isinstance(item, dict):
                raise ValueError("evidence items must be objects")
            evidence_id = item.get("evidence_id")
            if not isinstance(evidence_id, str) or not evidence_id.strip():
                raise ValueError("each evidence item requires evidence_id")
            if evidence_id in evidence_owner:
                raise ValueError("evidence IDs must be unique across criterion bundles")
            evidence_owner[evidence_id] = row.criterion_id
            all_evidence.append(item)

    lineage_input = []
    for item in all_evidence:
        if set(("evidence_id", "provenance_root", "derived_from")) - set(item):
            raise ValueError("evidence requires provenance_root and derived_from")
        lineage_input.append({
            "evidence_id": item["evidence_id"],
            "provenance_root": item["provenance_root"],
            "derived_from": item["derived_from"],
        })
    provenance = group_evidence_provenance(lineage_input)
    group_by_evidence = provenance["evidence_to_group"]

    reviews = []
    for row in rows:
        evidence = list(row.evidence)
        assessments = assess_evidence(
            claim=row.claim,
            evidence=evidence,
            evaluator=evaluator,
            evaluator_id=evaluator_id,
            evaluator_version=evaluator_version,
        )
        decision = adjudicate_claim(
            claim=row.claim,
            evidence=evidence,
            assessments=assessments,
            adjudicator=adjudicator,
            policy_id=policy_id,
            policy_version=policy_version,
        )
        verdict = decision["verdict"]
        outcome = {
            "ACCEPTED": "SUPPORTS",
            "REJECTED": "CHALLENGES",
            "UNCERTAIN": "PARTIAL",
            "NEEDS_MORE_EVIDENCE": "PARTIAL",
        }[verdict]
        referenced = tuple(decision["evidence_refs"])
        if not referenced:
            referenced = tuple(item["evidence_id"] for item in evidence)
        assessment_id = f"adjudication:{row.criterion_id}:{policy_id}:{policy_version}"
        criterion_assessment = CriterionAssessment(
            assessment_id=assessment_id,
            criterion_id=row.criterion_id,
            outcome=outcome,
            evidence_ids=referenced,
        )
        criterion_assessment.validate()
        lineage = tuple(
            EvidenceLineage(
                evidence_id=item["evidence_id"],
                provenance_root=group_by_evidence[item["evidence_id"]],
            )
            for item in all_evidence
            if evidence_owner[item["evidence_id"]] == row.criterion_id
        )
        reviews.append(CriterionEvidenceReview(
            assessment=criterion_assessment,
            evidence_lineage=lineage,
            adjudication=decision,
        ))
    return tuple(reviews)
