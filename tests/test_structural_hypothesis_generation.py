import unittest
from dataclasses import replace

from nca.question_generation import ResearchQuestion
from nca.structural_hypothesis_generation import generate_structural_hypotheses


class StructuralHypothesisGenerationTests(unittest.TestCase):
    def question(self, signatures):
        ids = tuple(f"ctx-{i}" for i in range(len(signatures)))
        return ResearchQuestion(
            question_id="q-structural", candidate_id="pat-apple",
            candidate_value="苹果",
            question_kind="CROSS_SOURCE_CONTEXT_REPLICATION",
            prompt="Check structural context relations in new material",
            context_ids=ids, context_signatures=tuple(signatures),
            article_ids=("a1", "a2"), source_ids=("s1", "s2"),
        )

    def test_generates_multiple_local_structural_candidates(self):
        question = self.question((
            ("我吃", "。"), ("我买", "。"),
            ("", "公司"), ("", "手机"),
        ))
        result = generate_structural_hypotheses(question)
        self.assertEqual(result.status, "CANDIDATES_GENERATED")
        self.assertGreaterEqual(len(result.proposals), 2)
        self.assertTrue(all(x.hypothesis.status == "CANDIDATE" for x in result.proposals))
        self.assertTrue(all(x.evidence_context_ids for x in result.proposals))
        self.assertTrue(all(x.interpretation == "STRUCTURAL_RELATION_ONLY" for x in result.proposals))
        self.assertTrue(all(x.hypothesis.question_id == question.question_id for x in result.proposals))

    def test_nonfunctional_anchor_is_rejected_not_forced_into_rule(self):
        question = self.question((
            ("", "公司"), ("", "手机"),
            ("我吃", "。"), ("我买", "。"),
        ))
        result = generate_structural_hypotheses(question)
        rejected = [x for x in result.rejected_patterns
                    if x.rule_kind == "LEFT_TO_RIGHT" and x.anchor_context == ""]
        self.assertEqual(len(rejected), 1)
        self.assertEqual(set(rejected[0].distinct_outcomes), {"公司", "手机"})
        self.assertTrue(rejected[0].evidence_context_ids)

    def test_unknown_when_no_local_relation_is_supported(self):
        question = self.question((("a", "x"), ("a", "y"), ("b", "x"), ("b", "y")))
        result = generate_structural_hypotheses(question)
        self.assertEqual(result.status, "UNKNOWN")
        self.assertEqual(result.unknown_reason, "NO_SUPPORTED_LOCAL_REGULARITY")
        self.assertEqual(result.proposals, ())

    def test_deterministic_ids_and_order(self):
        question = self.question((("l1", "r1"), ("l2", "r2"), ("l3", "r2")))
        first = generate_structural_hypotheses(question)
        second = generate_structural_hypotheses(question)
        self.assertEqual(first, second)

    def test_wrong_question_kind_is_rejected(self):
        question = replace(self.question((("l1", "r1"), ("l2", "r2"))),
                           question_kind="OTHER")
        with self.assertRaisesRegex(ValueError, "unsupported research question kind"):
            generate_structural_hypotheses(question)

    def test_empty_context_is_explicit_boundary_not_missing_data(self):
        question = self.question((("", "公司"), ("", "手机"), ("我吃", "。")))
        result = generate_structural_hypotheses(question)
        empty_anchor = [x for x in result.proposals
                        if x.rule_kind == "RIGHT_TO_LEFT"
                        and "<BOUNDARY>" in x.hypothesis.claim]
        self.assertTrue(empty_anchor)


if __name__ == "__main__":
    unittest.main()
