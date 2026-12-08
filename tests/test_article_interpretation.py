import unittest
from dataclasses import replace

from nca.article_interpretation import (
    ArticleEvidenceSpan, ArticleInterpretation, ClaimCandidate,
    ConceptCandidate, RelationCandidate, interpret_article,
)
from nca.cognition import Observation
from nca.claim_frame import ClaimFrame


class FakeInterpreter:
    interpreter_id = "test-semantic-adapter"
    interpreter_version = "1"

    def interpret(self, article):
        concept_span = ArticleEvidenceSpan.create(article, 0, 2)
        claim_span = ArticleEvidenceSpan.create(article, 0, len(article.content))
        concepts = (
            ConceptCandidate("c-model", "模型", "文章讨论的系统", (concept_span.span_id,)),
            ConceptCandidate("c-feedback", "反馈", "用于调整系统行为的信息", (claim_span.span_id,)),
        )
        return ArticleInterpretation(
            article_id=article.observation_id,
            interpreter_id=self.interpreter_id,
            interpreter_version=self.interpreter_version,
            spans=(concept_span, claim_span),
            concepts=concepts,
            claims=(ClaimCandidate(
                "claim-1", "反馈可以用于修正模型。", "descriptive",
                ("c-model", "c-feedback"), (claim_span.span_id,),
            ),),
            relations=(RelationCandidate(
                "rel-1", "c-feedback", "用于修正", "c-model", (claim_span.span_id,),
            ),),
        )


class ArticleInterpretationTests(unittest.TestCase):
    def setUp(self):
        self.article = Observation.create(
            "article-1", "模型通过反馈修正自身。", "source-a"
        )

    def test_injected_interpreter_returns_source_grounded_candidates(self):
        result = interpret_article(self.article, FakeInterpreter())
        self.assertEqual(result.article_id, self.article.observation_id)
        self.assertEqual(result.interpreter_id, "test-semantic-adapter")
        self.assertEqual(len(result.concepts), 2)
        self.assertEqual(len(result.claims), 1)
        self.assertEqual(len(result.relations), 1)
        for span in result.spans:
            self.assertEqual(
                self.article.content[span.start:span.end], span.text
            )
        self.assertEqual(result.concepts[0].status, "CANDIDATE")
        self.assertEqual(result.claims[0].status, "CANDIDATE")

    def test_serialized_projection_is_explicit_and_versioned(self):
        payload = interpret_article(self.article, FakeInterpreter()).to_dict()
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["interpreter_version"], "1")
        self.assertIn("evidence_span_ids", payload["claims"][0])


    def test_claim_candidate_accepts_only_matching_source_grounded_semantic_frame(self):
        result = FakeInterpreter().interpret(self.article)
        claim = result.claims[0]
        frame = ClaimFrame(
            claim_id=claim.claim_id, subject="模型", predicate="修正", object="自身",
            polarity="POSITIVE", modality="ASSERTED", conditions=(),
            population_scope=None, temporal_scope=None, quantitative_qualifiers=(),
            relation_kind="UNKNOWN", evidence_span_ids=claim.evidence_span_ids,
        )
        with_frame = replace(result, claims=(replace(claim, semantic_frame=frame),))
        with_frame.validate(self.article)
        self.assertEqual(with_frame.to_dict()["claims"][0]["semantic_frame"]["claim_id"], "claim-1")
        self.assertEqual(with_frame.to_dict()["claims"][0]["semantic_frame"]["schema_version"], 1)

        wrong_id = replace(frame, claim_id="another-claim")
        invalid = replace(result, claims=(replace(claim, semantic_frame=wrong_id),))
        with self.assertRaisesRegex(ValueError, "claim_id must match"):
            invalid.validate(self.article)

    def test_modified_source_span_is_rejected(self):
        result = FakeInterpreter().interpret(self.article)
        bad_span = replace(result.spans[0], text="伪造")
        tampered = replace(result, spans=(bad_span, *result.spans[1:]))
        with self.assertRaisesRegex(ValueError, "does not match"):
            tampered.validate(self.article)

    def test_unknown_evidence_reference_is_rejected(self):
        result = FakeInterpreter().interpret(self.article)
        bad_claim = replace(result.claims[0], evidence_span_ids=("missing",))
        tampered = replace(result, claims=(bad_claim,))
        with self.assertRaisesRegex(ValueError, "unknown evidence span"):
            tampered.validate(self.article)

    def test_unknown_concept_reference_is_rejected(self):
        result = FakeInterpreter().interpret(self.article)
        bad_relation = replace(result.relations[0], object_concept_id="missing")
        tampered = replace(result, relations=(bad_relation,))
        with self.assertRaisesRegex(ValueError, "unknown concept"):
            tampered.validate(self.article)

    def test_candidate_cannot_be_promoted_by_interpreter_output(self):
        result = FakeInterpreter().interpret(self.article)
        bad_concept = replace(result.concepts[0], status="ACCEPTED")
        tampered = replace(result, concepts=(bad_concept, *result.concepts[1:]))
        with self.assertRaisesRegex(ValueError, "cannot promote"):
            tampered.validate(self.article)

    def test_interpreter_identity_must_match_returned_result(self):
        result = FakeInterpreter().interpret(self.article)
        wrong = replace(result, interpreter_version="999")

        class Mismatch(FakeInterpreter):
            def interpret(self, article):
                return wrong

        with self.assertRaisesRegex(ValueError, "version does not match"):
            interpret_article(self.article, Mismatch())


if __name__ == "__main__":
    unittest.main()
