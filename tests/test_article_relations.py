import unittest
from dataclasses import replace

from nca.article_relations import ClaimRelationCandidate, ClaimRelationGraph
from nca.article_interpretation import ArticleEvidenceSpan
from nca.cognition import Observation


class ClaimRelationContractTests(unittest.TestCase):
    def setUp(self):
        self.article = Observation.create("article-relations", "甲支持乙，但丙限制乙。", "source")
        self.span = ArticleEvidenceSpan.create(self.article, 0, len(self.article.content))
        self.claim_ids = {"claim-a", "claim-b", "claim-c"}
        self.relation = ClaimRelationCandidate(
            "rel-a-b", "claim-a", "claim-b", "SUPPORTS", (self.span.span_id,),
            modality="ASSERTED",
        )

    def test_valid_directed_relation_graph(self):
        graph = ClaimRelationGraph((self.relation,))
        graph.validate(self.claim_ids, {self.span.span_id})

    def test_unknown_claim_endpoint_is_rejected(self):
        invalid = replace(self.relation, target_claim_id="missing")
        with self.assertRaisesRegex(ValueError, "unknown claim"):
            ClaimRelationGraph((invalid,)).validate(self.claim_ids, {self.span.span_id})

    def test_self_relation_is_rejected(self):
        invalid = replace(self.relation, target_claim_id="claim-a")
        with self.assertRaisesRegex(ValueError, "self-reference"):
            ClaimRelationGraph((invalid,)).validate(self.claim_ids, {self.span.span_id})

    def test_unknown_evidence_reference_is_rejected(self):
        invalid = replace(self.relation, evidence_span_ids=("missing-span",))
        with self.assertRaisesRegex(ValueError, "unknown evidence"):
            ClaimRelationGraph((invalid,)).validate(self.claim_ids, {self.span.span_id})

    def test_empty_evidence_is_rejected(self):
        invalid = replace(self.relation, evidence_span_ids=())
        with self.assertRaisesRegex(ValueError, "requires evidence"):
            ClaimRelationGraph((invalid,)).validate(self.claim_ids, {self.span.span_id})

    def test_duplicate_directed_edge_is_rejected_even_with_new_id(self):
        duplicate = replace(self.relation, relation_id="rel-duplicate")
        with self.assertRaisesRegex(ValueError, "duplicate directed"):
            ClaimRelationGraph((self.relation, duplicate)).validate(
                self.claim_ids, {self.span.span_id}
            )

    def test_opposite_direction_is_a_distinct_edge(self):
        reverse = replace(
            self.relation, relation_id="rel-b-a", source_claim_id="claim-b",
            target_claim_id="claim-a",
        )
        ClaimRelationGraph((self.relation, reverse)).validate(
            self.claim_ids, {self.span.span_id}
        )

    def test_relation_cannot_be_promoted_by_interpreter(self):
        invalid = replace(self.relation, status="ACCEPTED")
        with self.assertRaisesRegex(ValueError, "cannot be promoted"):
            ClaimRelationGraph((invalid,)).validate(
                self.claim_ids, {self.span.span_id}
            )

    def test_unknown_relation_kind_is_rejected(self):
        invalid = replace(self.relation, relation_kind="NEXT_TO")
        with self.assertRaisesRegex(ValueError, "unsupported"):
            ClaimRelationGraph((invalid,)).validate(
                self.claim_ids, {self.span.span_id}
            )


if __name__ == "__main__":
    unittest.main()
