import hashlib
import unittest

from nca.article_annotation import ArticleAnnotationError, validate_article_annotation_record
from nca.article_evaluation import FRAME_FIELDS


class ArticleAnnotationTests(unittest.TestCase):
    def setUp(self):
        self.article = "作者提出甲支持乙，但乙可能受到丙的反驳。"
        frame = {
            "subject": "甲", "predicate": "支持", "object": "乙",
            "polarity": "POSITIVE", "modality": "ASSERTED", "conditions": [],
            "population_scope": None, "temporal_scope": None,
            "quantitative_qualifiers": [], "relation_kind": "OTHER",
        }
        self.record = {
            "schema_version": 1,
            "case_id": "ANNOT-001",
            "source_sha256": hashlib.sha256(self.article.encode("utf-8")).hexdigest(),
            "annotator_id": "annotator-a",
            "claims": [
                {"claim_id": "c1", "frame": frame, "evidence_spans": [{"start": 0, "end": 7}]},
                {"claim_id": "c2", "frame": dict(frame, subject="乙"), "evidence_spans": [{"start": 7, "end": 13}]},
            ],
            "argument_structure": {
                "nodes": [
                    {"node_id": "n1", "claim_id": "c1", "roles": ["PREMISE"],
                     "attribution": "AUTHOR_STATED", "evidence_spans": [{"start": 0, "end": 7}]},
                    {"node_id": "n2", "claim_id": "c2", "roles": ["THESIS"],
                     "attribution": "AUTHOR_STATED", "evidence_spans": [{"start": 7, "end": 13}]},
                ],
                "links": [
                    {"link_id": "l1", "source_claim_id": "c1", "target_claim_id": "c2",
                     "link_kind": "SUPPORTS", "evidence_spans": [{"start": 0, "end": 13}]}
                ],
            },
        }

    def test_valid_annotation_is_normalized_without_mutating_input(self):
        result = validate_article_annotation_record(self.article, self.record)
        self.assertEqual(result["source_sha256"], self.record["source_sha256"])
        self.assertEqual(result["argument_structure"]["links"][0]["link_kind"], "SUPPORTS")
        self.assertEqual(result["claims"][0]["frame"].keys(), FRAME_FIELDS.__class__(FRAME_FIELDS))
        self.assertEqual(self.record["claims"][0]["evidence_spans"], [{"start": 0, "end": 7}])

    def test_rejects_annotation_for_different_source(self):
        with self.assertRaisesRegex(ArticleAnnotationError, "SHA-256"):
            validate_article_annotation_record(self.article + "改", self.record)

    def test_rejects_invalid_source_offsets(self):
        record = dict(self.record)
        record["claims"] = [dict(self.record["claims"][0], evidence_spans=[{"start": 0, "end": 999}])]
        with self.assertRaisesRegex(ArticleAnnotationError, "outside source"):
            validate_article_annotation_record(self.article, record)

    def test_rejects_argument_node_with_unknown_claim(self):
        record = dict(self.record)
        graph = dict(self.record["argument_structure"])
        graph["nodes"] = [dict(self.record["argument_structure"]["nodes"][0], claim_id="missing")]
        record["argument_structure"] = graph
        with self.assertRaisesRegex(ArticleAnnotationError, "unknown or duplicate claim"):
            validate_article_annotation_record(self.article, record)

    def test_rejects_argument_link_without_evidenced_nodes(self):
        record = dict(self.record)
        graph = dict(self.record["argument_structure"])
        graph["links"] = [dict(self.record["argument_structure"]["links"][0], target_claim_id="missing")]
        record["argument_structure"] = graph
        with self.assertRaisesRegex(ArticleAnnotationError, "unresolved"):
            validate_article_annotation_record(self.article, record)

    def test_rejects_unsupported_argument_role(self):
        record = dict(self.record)
        graph = dict(self.record["argument_structure"])
        graph["nodes"] = [dict(self.record["argument_structure"]["nodes"][0], roles=["MADE_UP"])]
        record["argument_structure"] = graph
        with self.assertRaisesRegex(ArticleAnnotationError, "roles are invalid"):
            validate_article_annotation_record(self.article, record)


if __name__ == "__main__":
    unittest.main()
