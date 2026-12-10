import unittest

from nca.article_interpretation import (
    ArticleEvidenceSpan, ArticleInterpretation, ClaimCandidate,
)
from nca.article_uncertainty_audit import audit_article_uncertainties
from nca.cognition import Observation
from nca.claim_frame import ClaimFrame


class ArticleUncertaintyAuditTests(unittest.TestCase):
    def setUp(self):
        self.article = Observation.create("article-audit", "文章内容。", "source-a")
        self.span = ArticleEvidenceSpan.create(self.article, 0, len(self.article.content))

    def interpretation(self, frame=None):
        claim = ClaimCandidate(
            "claim-1", "文章提出一个主张。", "descriptive", (),
            (self.span.span_id,), semantic_frame=frame,
        )
        return ArticleInterpretation(
            article_id=self.article.observation_id,
            interpreter_id="test-interpreter",
            interpreter_version="1",
            spans=(self.span,),
            concepts=(),
            claims=(claim,),
            relations=(),
        )

    def frame(self, unresolved_questions=()):
        return ClaimFrame(
            claim_id="claim-1", subject=None, predicate=None, object=None,
            polarity="UNKNOWN", modality="UNKNOWN", conditions=(),
            population_scope=None, temporal_scope=None,
            quantitative_qualifiers=(), relation_kind="UNKNOWN",
            evidence_span_ids=(self.span.span_id,),
            unresolved_questions=tuple(unresolved_questions),
        )

    def test_missing_frame_is_reported_as_structural_audit_not_interpreter_claim(self):
        result = audit_article_uncertainties(
            self.article, self.interpretation()
        )
        self.assertEqual(len(result.findings), 1)
        finding = result.findings[0]
        self.assertEqual(finding.kind, "SEMANTIC_FRAME_NOT_SUPPLIED")
        self.assertEqual(finding.origin, "STRUCTURAL_AUDIT")
        self.assertEqual(finding.status, "OPEN")
        self.assertEqual(finding.evidence_span_ids, (self.span.span_id,))
        self.assertEqual(result.capability_boundary, "STRUCTURAL_UNCERTAINTY_AUDIT_ONLY")

    def test_explicit_interpreter_questions_are_preserved_with_provenance(self):
        result = audit_article_uncertainties(
            self.article,
            self.interpretation(self.frame(("因果机制是否适用于所有地区？", "是否有定量证据？"))),
        )
        self.assertEqual(
            [item.question for item in result.findings],
            ["因果机制是否适用于所有地区？", "是否有定量证据？"],
        )
        self.assertTrue(all(item.origin == "INTERPRETER_DECLARED" for item in result.findings))
        self.assertTrue(all(item.kind == "INTERPRETER_DECLARED_QUESTION" for item in result.findings))

    def test_unspecified_frame_dimensions_are_reported_without_filling_them(self):
        result = audit_article_uncertainties(
            self.article, self.interpretation(self.frame())
        )
        dimensions = {
            item.dimension for item in result.findings
            if item.kind == "FRAME_DIMENSION_UNSPECIFIED"
        }
        self.assertEqual(dimensions, {
            "subject", "predicate", "object", "polarity", "modality",
            "population_scope", "temporal_scope", "relation_kind",
        })
        self.assertTrue(all(item.status == "OPEN" for item in result.findings))
        self.assertTrue(all(item.origin == "STRUCTURAL_AUDIT" for item in result.findings))

    def test_complete_frame_without_unresolved_questions_has_no_findings(self):
        frame = ClaimFrame(
            claim_id="claim-1", subject="水", predicate="循环", object="环境系统",
            polarity="POSITIVE", modality="ASSERTED", conditions=(),
            population_scope="地球系统", temporal_scope="持续过程",
            quantitative_qualifiers=(), relation_kind="OTHER",
            evidence_span_ids=(self.span.span_id,),
        )
        result = audit_article_uncertainties(
            self.article, self.interpretation(frame)
        )
        self.assertEqual(result.findings, ())

    def test_invalid_source_span_is_rejected_before_audit(self):
        tampered = ArticleEvidenceSpan(
            self.span.span_id, self.span.article_id, self.span.start,
            self.span.end, "伪造",
        )
        interpretation = self.interpretation()
        interpretation = ArticleInterpretation(
            article_id=interpretation.article_id,
            interpreter_id=interpretation.interpreter_id,
            interpreter_version=interpretation.interpreter_version,
            spans=(tampered,),
            concepts=(),
            claims=interpretation.claims,
            relations=(),
        )
        with self.assertRaisesRegex(ValueError, "does not match"):
            audit_article_uncertainties(self.article, interpretation)


if __name__ == "__main__":
    unittest.main()
