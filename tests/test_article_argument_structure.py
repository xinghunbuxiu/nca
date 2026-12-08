import unittest

from nca.article_argument_structure import ArgumentLink, ArgumentNode, ArgumentStructure


class ArticleArgumentStructureTests(unittest.TestCase):
    def setUp(self):
        self.claim_ids = {"c-thesis", "c-premise", "c-counter"}
        self.evidence_ids = {"span-a", "span-b"}

    def test_accepts_multi_role_intermediate_conclusion(self):
        graph = ArgumentStructure(
            nodes=(
                ArgumentNode("n1", "c-thesis", ("THESIS",), ("span-a",), "AUTHOR_STATED"),
                ArgumentNode("n2", "c-premise", ("PREMISE", "INTERMEDIATE_CONCLUSION"),
                             ("span-b",), "INTERPRETER_INFERRED"),
            ),
            links=(ArgumentLink("l1", "c-premise", "c-thesis", "SUPPORTS", ("span-a",)),),
        )
        graph.validate(self.claim_ids, self.evidence_ids)

    def test_rejects_dangling_claim_reference(self):
        graph = ArgumentStructure(nodes=(
            ArgumentNode("n1", "missing", ("THESIS",), ("span-a",)),
        ))
        with self.assertRaisesRegex(ValueError, "unknown claim"):
            graph.validate(self.claim_ids, self.evidence_ids)

    def test_rejects_unknown_evidence_span(self):
        graph = ArgumentStructure(nodes=(
            ArgumentNode("n1", "c-thesis", ("THESIS",), ("missing-span",)),
        ))
        with self.assertRaisesRegex(ValueError, "unknown evidence"):
            graph.validate(self.claim_ids, self.evidence_ids)

    def test_unresolved_role_cannot_be_mixed_with_resolved_role(self):
        graph = ArgumentStructure(nodes=(
            ArgumentNode("n1", "c-thesis", ("UNRESOLVED", "THESIS"), ("span-a",)),
        ))
        with self.assertRaisesRegex(ValueError, "UNRESOLVED cannot"):
            graph.validate(self.claim_ids, self.evidence_ids)

    def test_rejects_duplicate_claim_nodes(self):
        graph = ArgumentStructure(nodes=(
            ArgumentNode("n1", "c-thesis", ("THESIS",), ("span-a",)),
            ArgumentNode("n2", "c-thesis", ("PREMISE",), ("span-b",)),
        ))
        with self.assertRaisesRegex(ValueError, "only one argument node"):
            graph.validate(self.claim_ids, self.evidence_ids)

    def test_rejects_link_endpoint_without_argument_node(self):
        graph = ArgumentStructure(
            nodes=(ArgumentNode("n1", "c-thesis", ("THESIS",), ("span-a",)),),
            links=(ArgumentLink("l1", "c-premise", "c-thesis", "SUPPORTS", ("span-b",)),),
        )
        with self.assertRaisesRegex(ValueError, "unknown claim"):
            graph.validate(self.claim_ids, self.evidence_ids)

    def test_rejects_self_link(self):
        graph = ArgumentStructure(
            nodes=(ArgumentNode("n1", "c-thesis", ("THESIS",), ("span-a",)),),
            links=(ArgumentLink("l1", "c-thesis", "c-thesis", "SUPPORTS", ("span-a",)),),
        )
        with self.assertRaisesRegex(ValueError, "self-reference"):
            graph.validate(self.claim_ids, self.evidence_ids)


if __name__ == "__main__":
    unittest.main()
