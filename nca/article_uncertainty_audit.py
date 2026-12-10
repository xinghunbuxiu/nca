"""Auditable uncertainty extraction from a validated article interpretation.

This is a representation audit, not autonomous semantic understanding. It
surfaces interpreter-declared questions and explicitly unspecified frame
dimensions; it does not invent meanings, infer facts, or decide which omissions
matter to a particular task.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from nca.article_interpretation import ArticleInterpretation
from nca.cognition import Observation


_FRAME_DIMENSIONS = (
    ("subject", "subject"),
    ("predicate", "predicate"),
    ("object", "object"),
    ("polarity", "polarity"),
    ("modality", "modality"),
    ("population_scope", "population scope"),
    ("temporal_scope", "temporal scope"),
    ("relation_kind", "relation kind"),
)


@dataclass(frozen=True)
class ArticleUncertaintyFinding:
    finding_id: str
    kind: str
    claim_id: str
    question: str
    evidence_span_ids: tuple[str, ...]
    origin: str
    status: str = "OPEN"
    dimension: str | None = None

    def validate(self, interpretation: ArticleInterpretation) -> None:
        if not isinstance(self.finding_id, str) or not self.finding_id.strip():
            raise ValueError("finding_id must be non-empty")
        if self.kind not in {
            "INTERPRETER_DECLARED_QUESTION",
            "SEMANTIC_FRAME_NOT_SUPPLIED",
            "FRAME_DIMENSION_UNSPECIFIED",
        }:
            raise ValueError("unsupported uncertainty finding kind")
        if self.claim_id not in {claim.claim_id for claim in interpretation.claims}:
            raise ValueError("finding references an unknown claim")
        if not isinstance(self.question, str) or not self.question.strip():
            raise ValueError("question must be non-empty")
        if not isinstance(self.evidence_span_ids, tuple) or not self.evidence_span_ids:
            raise ValueError("finding requires evidence span references")
        if set(self.evidence_span_ids) - {span.span_id for span in interpretation.spans}:
            raise ValueError("finding references unknown evidence spans")
        if self.origin not in {"INTERPRETER_DECLARED", "STRUCTURAL_AUDIT"}:
            raise ValueError("unsupported uncertainty origin")
        if self.status != "OPEN":
            raise ValueError("uncertainty findings must remain OPEN")

        allowed_dimensions = {name for name, _ in _FRAME_DIMENSIONS}
        if self.kind == "FRAME_DIMENSION_UNSPECIFIED":
            if self.origin != "STRUCTURAL_AUDIT" or self.dimension not in allowed_dimensions:
                raise ValueError("frame dimension finding requires a known structural dimension")
        elif self.dimension is not None:
            raise ValueError("dimension is only valid for FRAME_DIMENSION_UNSPECIFIED")


@dataclass(frozen=True)
class ArticleUncertaintyAudit:
    article_id: str
    interpreter_id: str
    interpreter_version: str
    findings: tuple[ArticleUncertaintyFinding, ...]
    capability_boundary: str = "STRUCTURAL_UNCERTAINTY_AUDIT_ONLY"

    def to_dict(self) -> dict:
        return {
            "schema_version": 1,
            "article_id": self.article_id,
            "interpreter_id": self.interpreter_id,
            "interpreter_version": self.interpreter_version,
            "findings": [asdict(item) for item in self.findings],
            "capability_boundary": self.capability_boundary,
        }


def audit_article_uncertainties(
    article: Observation,
    interpretation: ArticleInterpretation,
) -> ArticleUncertaintyAudit:
    """Surface only explicit questions and structural omissions."""
    interpretation.validate(article)
    findings: list[ArticleUncertaintyFinding] = []

    for claim in interpretation.claims:
        frame = claim.semantic_frame
        if frame is None:
            findings.append(ArticleUncertaintyFinding(
                finding_id=f"{claim.claim_id}:semantic-frame-not-supplied",
                kind="SEMANTIC_FRAME_NOT_SUPPLIED",
                claim_id=claim.claim_id,
                question=(
                    "A semantic frame was not supplied for this claim. "
                    "Determine whether the missing structure matters to the task."
                ),
                evidence_span_ids=claim.evidence_span_ids,
                origin="STRUCTURAL_AUDIT",
            ))
            continue

        for dimension, label in _FRAME_DIMENSIONS:
            value = getattr(frame, dimension)
            unspecified = value is None or value == "UNKNOWN"
            if unspecified:
                findings.append(ArticleUncertaintyFinding(
                    finding_id=f"{claim.claim_id}:dimension:{dimension}",
                    kind="FRAME_DIMENSION_UNSPECIFIED",
                    claim_id=claim.claim_id,
                    question=(
                        f"The {label} is not specified in this claim frame. "
                        "Determine whether this dimension is necessary for the current task."
                    ),
                    evidence_span_ids=frame.evidence_span_ids,
                    origin="STRUCTURAL_AUDIT",
                    dimension=dimension,
                ))

        for index, question in enumerate(frame.unresolved_questions):
            findings.append(ArticleUncertaintyFinding(
                finding_id=f"{claim.claim_id}:unresolved:{index}",
                kind="INTERPRETER_DECLARED_QUESTION",
                claim_id=claim.claim_id,
                question=question,
                evidence_span_ids=frame.evidence_span_ids,
                origin="INTERPRETER_DECLARED",
            ))

    for finding in findings:
        finding.validate(interpretation)

    return ArticleUncertaintyAudit(
        article_id=article.observation_id,
        interpreter_id=interpretation.interpreter_id,
        interpreter_version=interpretation.interpreter_version,
        findings=tuple(findings),
    )
