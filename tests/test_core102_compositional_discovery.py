import unittest

from experiments.evaluate_core102_compositional_discovery import (
    MAX_AST_NODES,
    build_truth_grammar,
    describe_expression,
    evaluate_seed,
)


class Core102CompositionalDiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grammar, cls.by_size = build_truth_grammar()

    def test_candidate_grammar_uses_only_general_primitives_and_is_bounded(self):
        self.assertEqual(len(self.grammar), 870)
        self.assertEqual(MAX_AST_NODES, 8)
        self.assertEqual(
            {size: len(functions) for size, functions in self.by_size.items()},
            {1: 4, 2: 4, 3: 16, 4: 42, 5: 90, 6: 234, 7: 366, 8: 818},
        )

    def test_xor_is_composed_without_a_target_specific_primitive(self):
        target = 0
        for pattern in range(16):
            x0 = (pattern >> 3) & 1
            x3 = pattern & 1
            if x0 ^ x3:
                target |= 1 << pattern
        self.assertIn(target, self.grammar)
        self.assertEqual(
            describe_expression(self.grammar[target]),
            "((x0 OR x3) AND NOT((x0 AND x3)))",
        )

    def test_eight_node_budget_does_not_contain_the_conditional_target(self):
        target = 0
        for pattern in range(16):
            x0 = (pattern >> 3) & 1
            x1 = (pattern >> 2) & 1
            x2 = (pattern >> 1) & 1
            x3 = pattern & 1
            label = (x0 ^ x3) if x2 else x1
            if label:
                target |= 1 << pattern
        self.assertNotIn(target, self.grammar)

    def test_xor_generalizes_and_primitive_baseline_does_not(self):
        result = evaluate_seed("xor", 700, self.grammar)
        self.assertGreaterEqual(result["test_accuracy"], 0.95)
        self.assertLess(result["primitive_test_accuracy"], 0.60)
        self.assertEqual(result["candidate_count"], 870)
        self.assertEqual(
            result["selected_expression"],
            "((x0 OR x3) AND NOT((x0 AND x3)))",
        )
        self.assertEqual(result["split_sizes"], {
            "train": 1200, "validation": 600, "test": 600
        })

    def test_random_negative_control_does_not_produce_high_test_accuracy(self):
        result = evaluate_seed("random", 700, self.grammar)
        self.assertLess(result["test_accuracy"], 0.65)
        self.assertGreater(result["test_accuracy"], 0.35)


if __name__ == "__main__":
    unittest.main()
