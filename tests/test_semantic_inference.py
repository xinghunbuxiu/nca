import json
import unittest

from nca.article_interpretation import ArticleEvidenceSpan
from nca.cognition import Observation
from nca.semantic_inference import (
    SemanticInferenceError, SemanticInferenceUnavailable,
    decode_claim_frames, run_semantic_inference, interpret_article_with_backend,
)


class FixtureBackend:
    backend_id = "fixture-backend"
    backend_version = "0.1"

    def __init__(self, output):
        self.output = output
        self.request = None

    def infer(self, request):
        self.request = request
        return self.output


class SemanticInferenceTests(unittest.TestCase):
    def setUp(self):
        self.article = Observation.create("article-semantic-1", "模型通过反馈修正自身。", "source-x")
        self.span = ArticleEvidenceSpan.create(self.article, 0, len(self.article.content))
        self.payload = {
            "schema_version": 1,
            "claim_frames": [{
                "claim_id": "claim-1", "subject": "模型", "predicate": "修正", "object": "自身",
                "polarity": "POSITIVE", "modality": "ASSERTED", "conditions": [],
                "population_scope": None, "temporal_scope": None, "quantitative_qualifiers": [],
                "relation_kind": "UNKNOWN", "evidence_span_ids": [self.span.span_id],
                "unresolved_questions": ["反馈的具体机制是什么？"],
            }],
        }

    def raw(self):
        return json.dumps(self.payload, ensure_ascii=False)

    def test_backend_request_and_frames_are_source_grounded(self):
        backend = FixtureBackend(self.raw())
        result = run_semantic_inference(self.article, (self.span,), backend)
        self.assertEqual(result.backend_id, "fixture-backend")
        self.assertEqual(result.article_id, self.article.observation_id)
        self.assertEqual(result.frames[0].claim_id, "claim-1")
        self.assertEqual(result.frames[0].evidence_span_ids, (self.span.span_id,))
        self.assertEqual(result.claim_relations, ())
        self.assertEqual(result.argument_structure.nodes, ())
        self.assertEqual(backend.request.article_text, self.article.content)
        self.assertEqual(len(result.raw_output_sha256), 64)


    def test_backend_frames_are_bound_into_validated_article_interpretation(self):
        backend = FixtureBackend(self.raw())
        interpretation, inference = interpret_article_with_backend(
            self.article, (self.span,), backend
        )
        self.assertEqual(interpretation.interpreter_id, "fixture-backend")
        self.assertEqual(interpretation.interpreter_version, "0.1")
        self.assertEqual(len(interpretation.claims), 1)
        claim = interpretation.claims[0]
        self.assertEqual(claim.claim_id, "claim-1")
        self.assertEqual(claim.semantic_frame, inference.frames[0])
        self.assertEqual(claim.evidence_span_ids, (self.span.span_id,))
        self.assertEqual(claim.text, self.span.text)
        self.assertEqual(interpretation.concepts, ())
        self.assertEqual(interpretation.relations, ())
        self.assertEqual(interpretation.claim_relations, ())
        interpretation.validate(self.article)

    def test_semantic_backend_relations_bind_to_claim_graph_and_keep_candidate_status(self):
        self.payload["claim_frames"].append({
            "claim_id": "claim-2", "subject": "反馈", "predicate": "调整", "object": "参数",
            "polarity": "POSITIVE", "modality": "POSSIBLE", "conditions": [],
            "population_scope": None, "temporal_scope": None, "quantitative_qualifiers": [],
            "relation_kind": "UNKNOWN", "evidence_span_ids": [self.span.span_id],
            "unresolved_questions": [],
        })
        self.payload["claim_relations"] = [{
            "relation_id": "rel-1", "source_claim_id": "claim-1",
            "target_claim_id": "claim-2", "relation_kind": "SUPPORTS",
            "evidence_span_ids": [self.span.span_id], "modality": "POSSIBLE",
        }]
        interpretation, inference = interpret_article_with_backend(
            self.article, (self.span,), FixtureBackend(self.raw())
        )
        self.assertEqual(len(inference.claim_relations), 1)
        self.assertEqual(interpretation.claim_relations[0].relation_kind, "SUPPORTS")
        self.assertEqual(interpretation.claim_relations[0].status, "CANDIDATE")
        self.assertEqual(interpretation.to_dict()["claim_relations"][0]["source_claim_id"], "claim-1")

    def test_argument_graph_is_decoded_and_bound_into_interpretation(self):
        self.payload['claim_frames'].append({'claim_id': 'claim-2', 'subject': '反馈', 'predicate': '修正', 'object': '模型', 'polarity': 'POSITIVE', 'modality': 'POSSIBLE', 'conditions': [], 'population_scope': None, 'temporal_scope': None, 'quantitative_qualifiers': [], 'relation_kind': 'UNKNOWN', 'evidence_span_ids': [self.span.span_id]})
        self.payload['argument_structure'] = {'nodes': [{'node_id': 'n1', 'claim_id': 'claim-1', 'roles': ['THESIS'], 'evidence_span_ids': [self.span.span_id], 'attribution': 'AUTHOR_STATED'}, {'node_id': 'n2', 'claim_id': 'claim-2', 'roles': ['PREMISE'], 'evidence_span_ids': [self.span.span_id], 'attribution': 'INTERPRETER_INFERRED'}], 'links': [{'link_id': 'l1', 'source_claim_id': 'claim-2', 'target_claim_id': 'claim-1', 'link_kind': 'SUPPORTS', 'evidence_span_ids': [self.span.span_id]}]}
        interpretation, inference = interpret_article_with_backend(self.article, (self.span,), FixtureBackend(self.raw()))
        self.assertEqual(len(inference.argument_structure.nodes), 2)
        self.assertEqual(len(interpretation.argument_structure.links), 1)
        self.assertEqual(interpretation.argument_structure.links[0].status, 'CANDIDATE')

    def test_argument_graph_rejects_unknown_claim(self):
        self.payload['argument_structure'] = {'nodes': [{'node_id': 'n1', 'claim_id': 'missing', 'roles': ['THESIS'], 'evidence_span_ids': [self.span.span_id]}], 'links': []}
        with self.assertRaisesRegex(SemanticInferenceError, 'unknown claim'):
            run_semantic_inference(self.article, (self.span,), FixtureBackend(self.raw()))

    def test_argument_graph_rejects_unknown_evidence(self):
        self.payload['argument_structure'] = {'nodes': [{'node_id': 'n1', 'claim_id': 'claim-1', 'roles': ['THESIS'], 'evidence_span_ids': ['foreign-span']}], 'links': []}
        with self.assertRaisesRegex(SemanticInferenceError, 'unknown evidence'):
            run_semantic_inference(self.article, (self.span,), FixtureBackend(self.raw()))

    def test_argument_link_requires_both_claims_to_have_nodes(self):
        self.payload['claim_frames'].append({'claim_id': 'claim-2', 'subject': '反馈', 'predicate': '调整', 'object': '模型', 'polarity': 'POSITIVE', 'modality': 'POSSIBLE', 'conditions': [], 'population_scope': None, 'temporal_scope': None, 'quantitative_qualifiers': [], 'relation_kind': 'UNKNOWN', 'evidence_span_ids': [self.span.span_id]})
        self.payload['argument_structure'] = {'nodes': [{'node_id': 'n1', 'claim_id': 'claim-1', 'roles': ['THESIS'], 'evidence_span_ids': [self.span.span_id]}], 'links': [{'link_id': 'l1', 'source_claim_id': 'claim-2', 'target_claim_id': 'claim-1', 'link_kind': 'SUPPORTS', 'evidence_span_ids': [self.span.span_id]}]}
        with self.assertRaisesRegex(SemanticInferenceError, 'unknown claim'):
            run_semantic_inference(self.article, (self.span,), FixtureBackend(self.raw()))

    def test_semantic_relation_with_unknown_claim_is_rejected(self):
        self.payload["claim_relations"] = [{
            "relation_id": "rel-1", "source_claim_id": "claim-1",
            "target_claim_id": "missing", "relation_kind": "CAUSES",
            "evidence_span_ids": [self.span.span_id], "modality": "UNKNOWN",
        }]
        with self.assertRaisesRegex(SemanticInferenceError, "unknown claim"):
            run_semantic_inference(self.article, (self.span,), FixtureBackend(self.raw()))

    def test_semantic_relation_cannot_be_self_referential(self):
        self.payload["claim_relations"] = [{
            "relation_id": "rel-1", "source_claim_id": "claim-1",
            "target_claim_id": "claim-1", "relation_kind": "SUPPORTS",
            "evidence_span_ids": [self.span.span_id], "modality": "UNKNOWN",
        }]
        with self.assertRaisesRegex(SemanticInferenceError, "self-reference"):
            run_semantic_inference(self.article, (self.span,), FixtureBackend(self.raw()))

    def test_backend_frame_cannot_escape_supplied_evidence(self):
        self.payload["claim_frames"][0]["evidence_span_ids"] = ["foreign-span"]
        backend = FixtureBackend(self.raw())
        with self.assertRaisesRegex(SemanticInferenceError, "unknown evidence"):
            interpret_article_with_backend(self.article, (self.span,), backend)

    def test_missing_backend_fails_explicitly(self):
        with self.assertRaises(SemanticInferenceUnavailable):
            run_semantic_inference(self.article, (self.span,), None)

    def test_invalid_json_is_rejected(self):
        with self.assertRaisesRegex(SemanticInferenceError, "valid JSON"):
            decode_claim_frames("{", {self.span.span_id})

    def test_duplicate_json_keys_are_rejected(self):
        with self.assertRaisesRegex(SemanticInferenceError, "duplicate JSON key"):
            decode_claim_frames('{"schema_version":1,"schema_version":1,"claim_frames":[]}', set())

    def test_unknown_fields_are_rejected(self):
        self.payload["claim_frames"][0]["confidence"] = 0.99
        with self.assertRaisesRegex(SemanticInferenceError, "unknown fields"):
            decode_claim_frames(self.raw(), {self.span.span_id})

    def test_dangling_evidence_is_rejected(self):
        self.payload["claim_frames"][0]["evidence_span_ids"] = ["not-in-article"]
        with self.assertRaisesRegex(SemanticInferenceError, "unknown evidence"):
            decode_claim_frames(self.raw(), {self.span.span_id})

    def test_duplicate_claim_ids_are_rejected(self):
        self.payload["claim_frames"].append(dict(self.payload["claim_frames"][0]))
        with self.assertRaisesRegex(SemanticInferenceError, "duplicate claim_id"):
            decode_claim_frames(self.raw(), {self.span.span_id})

    def test_backend_failure_is_not_silently_replaced(self):
        class BrokenBackend(FixtureBackend):
            def infer(self, request):
                raise TimeoutError("provider timeout")
        with self.assertRaisesRegex(SemanticInferenceError, "failed") as raised:
            run_semantic_inference(self.article, (self.span,), BrokenBackend(""))
        self.assertIsInstance(raised.exception.__cause__, TimeoutError)

    def test_tampered_source_span_is_rejected_before_backend_call(self):
        from dataclasses import replace
        bad_span = replace(self.span, text="伪造")
        backend = FixtureBackend(self.raw())
        with self.assertRaisesRegex(ValueError, "does not match"):
            run_semantic_inference(self.article, (bad_span,), backend)
        self.assertIsNone(backend.request)


if __name__ == "__main__":
    unittest.main()
