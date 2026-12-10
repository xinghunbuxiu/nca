import tempfile
import unittest
import hashlib
from types import SimpleNamespace
from pathlib import Path

from nca.article_interpretation import (
    ArticleEvidenceSpan, ArticleInterpretation, ClaimCandidate,
    ConceptCandidate, RelationCandidate, interpret_article,
)
from nca.article_knowledge_projection import project_article_interpretation
from nca.cognition import Observation
from nca.claim_frame import ClaimFrame
from nca.knowledge_archive import KnowledgeArchive
from nca.semantic_inference import interpret_article_with_backend
from nca.article_relations import ClaimRelationCandidate
from nca.article_argument_structure import ArgumentNode, ArgumentStructure


class FixedInterpreter:
    interpreter_id = "fixture-interpreter"
    interpreter_version = "test-1"

    def interpret(self, article):
        first = ArticleEvidenceSpan.create(article, 0, 2)
        second = ArticleEvidenceSpan.create(article, 2, len(article.content))
        whole = ArticleEvidenceSpan.create(article, 0, len(article.content))
        return ArticleInterpretation(
            article_id=article.observation_id,
            interpreter_id=self.interpreter_id,
            interpreter_version=self.interpreter_version,
            spans=(first, second, whole),
            concepts=(
                ConceptCandidate("concept-model", "模型", "被讨论的系统", (first.span_id,)),
                ConceptCandidate("concept-feedback", "反馈", "用于调整系统的信息", (second.span_id,)),
            ),
            claims=(
                ClaimCandidate(
                    "claim-feedback", "反馈可以用于修正模型。", "descriptive",
                    ("concept-model", "concept-feedback"), (whole.span_id,),
                    semantic_frame=ClaimFrame(
                        claim_id="claim-feedback", subject="反馈", predicate="修正", object="模型",
                        polarity="POSITIVE", modality="ASSERTED", conditions=(),
                        population_scope=None, temporal_scope=None, quantitative_qualifiers=(),
                        relation_kind="UNKNOWN", evidence_span_ids=(whole.span_id,),
                    ),
                ),
            ),
            relations=(
                RelationCandidate(
                    "relation-feedback", "concept-feedback", "用于修正",
                    "concept-model", (whole.span_id,),
                ),
            ),
        )


class ArticleKnowledgeProjectionTests(unittest.TestCase):
    def setUp(self):
        self.article = Observation.create(
            "article-projection-1", "模型通过反馈修正自身。", "uploaded-source-1"
        )
        self.interpretation = interpret_article(self.article, FixedInterpreter())

    def test_projects_closed_source_evidence_and_candidate_record_set(self):
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            result = project_article_interpretation(
                archive=archive, article=self.article,
                interpretation=self.interpretation,
                created_at="2026-12-08T00:00:00Z", language="zh",
            )
            self.assertEqual(result["record_count"], 9)
            self.assertEqual(result["validation"]["record_count"], 9)
            self.assertEqual(result["lifecycle_state"], "UNDER_REVIEW")
            self.assertFalse(result["truth_assessment_performed"])
            stored = [
                archive.get_record(digest)
                for digest in result["record_blob_digests"]
            ]
            by_type = {}
            for row in stored:
                by_type.setdefault(row["record_type"], []).append(row)
            self.assertEqual(len(by_type["source"]), 1)
            self.assertEqual(len(by_type["evidence"]), 3)
            self.assertEqual(len(by_type["concept"]), 2)
            self.assertEqual(len(by_type["claim"]), 1)
            self.assertEqual(
                len(by_type["claim"][0]["provenance"]["parents"]), 2
            )
            self.assertEqual(len(by_type["relation"]), 1)
            self.assertEqual(len(by_type["learning_event"]), 1)
            self.assertTrue(all(row["lifecycle"]["state"] != "ACCEPTED" for row in stored))

            source = by_type["source"][0]
            self.assertEqual(
                archive.get_object(source["payload"]["object_digest"]),
                self.article.content.encode("utf-8"),
            )
            evidence = by_type["evidence"][0]
            start = evidence["payload"]["locator"]["byte_start"]
            end = evidence["payload"]["locator"]["byte_end"]
            raw = archive.get_object(source["payload"]["object_digest"])
            excerpt = raw[start:end].decode("utf-8")
            self.assertTrue(excerpt)
            self.assertEqual(
                evidence["payload"]["excerpt_digest"],
                "sha256:" + __import__("hashlib").sha256(excerpt.encode("utf-8")).hexdigest(),
            )



    def test_real_in_process_inference_result_round_trips_into_archive(self):
        class DeterministicBackend:
            backend_id = "deterministic-test-backend"
            backend_version = "test-2"

            def infer(self, request):
                span_id = request.evidence_spans[0].span_id
                import json
                return json.dumps({
                    "schema_version": 1,
                    "claim_frames": [{
                        "claim_id": "claim-e2e",
                        "subject": "反馈",
                        "predicate": "修正",
                        "object": "模型",
                        "polarity": "POSITIVE",
                        "modality": "ASSERTED",
                        "conditions": [],
                        "population_scope": None,
                        "temporal_scope": None,
                        "quantitative_qualifiers": [],
                        "relation_kind": "UNKNOWN",
                        "evidence_span_ids": [span_id],
                        "unresolved_questions": [],
                    }],
                }, ensure_ascii=False)

        span = ArticleEvidenceSpan.create(self.article, 0, len(self.article.content))
        interpretation, inference = interpret_article_with_backend(
            self.article, (span,), DeterministicBackend()
        )
        self.assertEqual(interpretation.claims[0].claim_id, "claim-e2e")
        self.assertEqual(inference.backend_id, "deterministic-test-backend")
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            result = project_article_interpretation(
                archive=archive, article=self.article,
                interpretation=interpretation,
                created_at="2026-12-08T00:00:00Z", language="zh",
                inference_result=inference,
            )
            self.assertEqual(
                archive.get_object(result["inference_output_digest"]),
                inference.raw_output.encode("utf-8"),
            )
            stored = [archive.get_record(x) for x in result["record_blob_digests"]]
            audit = next(
                row for row in stored
                if row["record_type"] == "evidence"
                and row["payload"].get("locator", {}).get("structured_path")
                    == "semantic_inference.raw_backend_output"
            )
            event = next(row for row in stored if row["record_type"] == "learning_event")
            self.assertEqual(event["payload"]["result_ref"]["record_id"], audit["record_id"])
            self.assertEqual(event["payload"]["model_version"], "test-2")
            self.assertEqual(result["lifecycle_state"], "UNDER_REVIEW")
            self.assertFalse(result["truth_assessment_performed"])

    def test_persists_raw_semantic_inference_output_and_links_learning_event(self):
        raw = '{"schema_version":1,"claim_frames":[{"claim_id":"claim-feedback"}]}'
        inference = SimpleNamespace(
            article_id=self.article.observation_id,
            backend_id=self.interpretation.interpreter_id,
            backend_version=self.interpretation.interpreter_version,
            raw_output=raw,
            raw_output_sha256=hashlib.sha256(raw.encode("utf-8")).hexdigest(),
            frames=(self.interpretation.claims[0].semantic_frame,),
        )
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            result = project_article_interpretation(
                archive=archive, article=self.article,
                interpretation=self.interpretation,
                created_at="2026-12-08T00:00:00Z", language="zh",
                inference_result=inference,
            )
            self.assertEqual(result["record_count"], 10)
            digest = result["inference_output_digest"]
            self.assertEqual(archive.get_object(digest), raw.encode("utf-8"))
            stored = [archive.get_record(x) for x in result["record_blob_digests"]]
            audit_evidence = [
                row for row in stored
                if row["record_type"] == "evidence"
                and row["payload"].get("locator", {}).get("structured_path")
            ]
            self.assertEqual(len(audit_evidence), 1)
            event = next(row for row in stored if row["record_type"] == "learning_event")
            self.assertEqual(event["payload"]["result_ref"]["record_id"], audit_evidence[0]["record_id"])
            self.assertEqual(event["payload"]["model_version"], "test-1")

    def test_rejects_mismatched_inference_digest_before_archive_write(self):
        inference = SimpleNamespace(
            article_id=self.article.observation_id,
            backend_id=self.interpretation.interpreter_id,
            backend_version=self.interpretation.interpreter_version,
            raw_output='{"ok":true}',
            raw_output_sha256="sha256:" + "0" * 64,
            frames=(self.interpretation.claims[0].semantic_frame,),
        )
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                project_article_interpretation(
                    archive=archive, article=self.article,
                    interpretation=self.interpretation,
                    inference_result=inference,
                )
            self.assertEqual(list(Path(root).rglob("*.json")), [])

    def test_claim_relations_are_projected_between_claim_records(self):
        from dataclasses import replace
        first = self.interpretation.claims[0]
        second = replace(
            first, claim_id="claim-feedback-followup",
            semantic_frame=replace(first.semantic_frame, claim_id="claim-feedback-followup"),
        )
        relation = ClaimRelationCandidate(
            "claim-relation-1", first.claim_id, second.claim_id, "QUALIFIES",
            (first.evidence_span_ids[0],), modality="POSSIBLE",
        )
        interpretation = replace(
            self.interpretation, claims=(first, second), claim_relations=(relation,)
        )
        interpretation.validate(self.article)
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            result = project_article_interpretation(
                archive=archive, article=self.article, interpretation=interpretation,
                created_at="2026-12-08T00:00:00Z", language="zh",
            )
            stored = [archive.get_record(x) for x in result["record_blob_digests"]]
            claim_records = {r["record_id"]: r for r in stored if r["record_type"] == "claim"}
            relation_record = next(
                r for r in stored
                if r["record_type"] == "relation"
                and r["payload"]["predicate"] == "QUALIFIES"
            )
            self.assertEqual(relation_record["payload"]["scope"], "POSSIBLE")
            self.assertIn(relation_record["payload"]["subject"]["record_id"], claim_records)
            self.assertIn(relation_record["payload"]["object"]["record_id"], claim_records)
            self.assertTrue(relation_record["payload"]["evidence_refs"])

    def test_exact_retry_is_idempotent(self):
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            args = dict(
                archive=archive, article=self.article,
                interpretation=self.interpretation,
                created_at="2026-12-08T00:00:00Z", language="zh",
            )
            first = project_article_interpretation(**args)
            second = project_article_interpretation(**args)
            self.assertEqual(first, second)

    def test_interpretation_for_another_article_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            other = Observation.create("other-article", "不同内容", "source-2")
            with self.assertRaisesRegex(ValueError, "different article"):
                project_article_interpretation(
                    archive=KnowledgeArchive(root), article=other,
                    interpretation=self.interpretation,
                )


    def test_projection_preserves_author_vs_interpreter_attribution(self):
        from dataclasses import replace

        claim = self.interpretation.claims[0]
        evidence = claim.evidence_span_ids
        for attribution, expected_kind in (
            ("AUTHOR_STATED", "SOURCE_ASSERTION"),
            ("INTERPRETER_INFERRED", "NCA_INFERENCE"),
            ("UNRESOLVED", "NCA_INFERENCE"),
        ):
            interpretation = replace(
                self.interpretation,
                argument_structure=ArgumentStructure(nodes=(
                    ArgumentNode(
                        node_id=f"node-{attribution}",
                        claim_id=claim.claim_id,
                        roles=("UNRESOLVED",),
                        evidence_span_ids=evidence,
                        attribution=attribution,
                    ),
                )),
            )
            with tempfile.TemporaryDirectory() as root:
                archive = KnowledgeArchive(root)
                result = project_article_interpretation(
                    archive=archive,
                    article=self.article,
                    interpretation=interpretation,
                    created_at="2026-12-08T00:00:00Z",
                    language="zh",
                )
                stored = [
                    archive.get_record(digest)
                    for digest in result["record_blob_digests"]
                ]
                projected = next(
                    row for row in stored if row["record_type"] == "claim"
                )
                self.assertEqual(projected["payload"]["claim_kind"], expected_kind)
                self.assertEqual(
                    projected["payload"]["qualifiers"]["attribution"],
                    attribution,
                )

if __name__ == "__main__":
    unittest.main()
