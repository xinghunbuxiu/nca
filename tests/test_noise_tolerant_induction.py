import unittest

from nca.induction import InputOutputExample
from nca.noise_tolerant_induction import induce_noise_tolerant_rules


class NoiseTolerantInductionTests(unittest.TestCase):
    def setUp(self):
        self.noisy = (
            InputOutputExample(1, "B"),
            InputOutputExample(2, "A"),
            InputOutputExample(4, "B"),
        )

    def test_zero_budget_rejects_single_contradictory_label(self):
        self.assertEqual(
            induce_noise_tolerant_rules(
                self.noisy, max_modulus=2, max_mismatches=0
            ),
            (),
        )

    def test_one_mismatch_budget_preserves_competing_candidates(self):
        rules = induce_noise_tolerant_rules(
            self.noisy, max_modulus=2, max_mismatches=1
        )
        self.assertGreaterEqual(len(rules), 2)
        self.assertTrue(all(rule.mismatch_count == 1 for rule in rules))
        self.assertTrue(all(rule.training_example_count == 3 for rule in rules))
        self.assertTrue(any(rule.family == "modulo" for rule in rules))

    def test_mismatch_indices_preserve_exact_conflicting_examples(self):
        rules = induce_noise_tolerant_rules(
            self.noisy, max_modulus=2, max_mismatches=1
        )
        modulo = next(rule for rule in rules if rule.family == "modulo")
        mismatched = tuple(self.noisy[index] for index in modulo.mismatch_indices)
        self.assertEqual(len(mismatched), 1)
        self.assertIn(mismatched[0].input_value, {2, 4})

    def test_conflicting_duplicate_inputs_are_retained_as_observations(self):
        rows = (
            InputOutputExample(2, "A"),
            InputOutputExample(2, "B"),
            InputOutputExample(4, "A"),
        )
        rules = induce_noise_tolerant_rules(
            rows, max_modulus=2, max_mismatches=1
        )
        self.assertTrue(rules)
        self.assertTrue(all(rule.training_example_count == 3 for rule in rules))
        self.assertTrue(all(rule.mismatch_count == 1 for rule in rules))

    def test_unobserved_bucket_remains_unknown(self):
        rules = induce_noise_tolerant_rules(
            (InputOutputExample(2, "A"), InputOutputExample(4, "A")),
            max_modulus=2,
            max_mismatches=0,
        )
        modulo = next(rule for rule in rules if rule.family == "modulo")
        self.assertIsNone(modulo.predict(3))

    def test_candidate_generation_budget_is_enforced(self):
        with self.assertRaises(ValueError):
            induce_noise_tolerant_rules(
                self.noisy,
                max_modulus=4,
                max_mismatches=3,
                max_candidates=1,
            )

    def test_invalid_budgets_and_empty_examples_rejected(self):
        with self.assertRaises(ValueError):
            induce_noise_tolerant_rules(())
        with self.assertRaises(ValueError):
            induce_noise_tolerant_rules(self.noisy, max_mismatches=-1)
        with self.assertRaises(ValueError):
            induce_noise_tolerant_rules(self.noisy, max_candidates=0)


if __name__ == "__main__":
    unittest.main()
