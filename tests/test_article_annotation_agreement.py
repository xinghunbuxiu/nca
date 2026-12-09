import copy
import unittest

from nca.article_annotation_agreement import compare_article_annotations
from nca.article_annotation import ArticleAnnotationError


class ArticleAnnotationAgreementTests(unittest.TestCase):
    def setUp(self):
        import hashlib
        self.article = "作者提出甲支持乙，但乙可能受到丙的反驳。"
        frame = {
            "subject": "甲", "predicate": "支持", "object": "乙",
            "polarity": "POSITIVE", "modality": "ASSERTED", "conditions": [],
            "population_scope": None, "temporal_scope": None,
            "quantitative_qualifiers": [], "relation_kind": "OTHER",
        }
        self.a = {
            "schema_version": 1, "case_id": "ANNOT-001",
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
                "links": [{"link_id": "l1", "source_claim_id": "c1", "target_claim_id": "c2",
                           "link_kind": "SUPPORTS", "evidence_spans": [{"start": 0, "end": 13}]}],
            },
        }
        self.b = copy.deepcopy(self.a)
        self.b["annotator_id"] = "annotator-b"
        for claim in self.b["claims"]:
            claim["claim_id"] = "b-" + claim["claim_id"]
        for node in self.b["argument_structure"]["nodes"]:
            node["node_id"] = "b-" + node["node_id"]
            node["claim_id"] = "b-" + node["claim_id"]
        for link in self.b["argument_structure"]["links"]:
            link["link_id"] = "b-" + link["link_id"]
            link["source_claim_id"] = "b-" + link["source_claim_id"]
            link["target_claim_id"] = "b-" + link["target_claim_id"]

    def test_identical_independent_annotations_have_full_agreement(self):
        result = compare_article_annotations(self.article, self.a, self.b)
        self.assertEqual(result["claim_span_agreement"]["f1"], 1.0)
        self.assertEqual(result["exact_frame_agreement"]["agreement_rate"], 1.0)
        self.assertEqual(result["argument_role_agreement"]["f1"], 1.0)
        self.assertEqual(result["argument_link_agreement"]["f1"], 1.0)
        self.assertEqual(result["interpretation"], "PRE_ADJUDICATION_AGREEMENT_ONLY_NOT_TRUTH_OR_QUALITY")

    def test_claim_segmentation_disagreement_is_not_hidden_by_overlap(self):
        self.b["claims"][0]["evidence_spans"] = [{"start": 0, "end": 6}]
        result = compare_article_annotations(self.article, self.a, self.b)
        self.assertEqual(result["claim_span_agreement"]["matched"], 1)
        self.assertEqual(result["claim_span_agreement"]["f1"], 0.5)

    def test_frame_and_argument_disagreements_are_reported_separately(self):
        self.b["claims"][0]["frame"]["polarity"] = "NEGATIVE"
        self.b["argument_structure"]["nodes"][0]["roles"] = ["THESIS"]
        self.b["argument_structure"]["links"][0]["link_kind"] = "ATTACKS"
        result = compare_article_annotations(self.article, self.a, self.b)
        self.assertEqual(result["exact_frame_agreement"]["agreement_rate"], 0.5)
        self.assertEqual(result["frame_field_agreement"]["polarity"]["agreement_rate"], 0.5)
        self.assertAlmostEqual(result["argument_role_agreement"]["f1"], 2 / 3)
        self.assertEqual(result["argument_link_agreement"]["matched"], 0)

    def test_rejects_same_annotator_identity(self):
        self.b["annotator_id"] = self.a["annotator_id"]
        with self.assertRaisesRegex(ArticleAnnotationError, "distinct annotator"):
            compare_article_annotations(self.article, self.a, self.b)

    def test_rejects_different_case(self):
        self.b["case_id"] = "OTHER"
        with self.assertRaisesRegex(ArticleAnnotationError, "same case"):
            compare_article_annotations(self.article, self.a, self.b)


if __name__ == "__main__":
    unittest.main()
