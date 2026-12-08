import unittest

from nca.induction import (
    InputOutputExample,
    derive_discriminating_proposals,
    induce_candidate_rules,
)


class CandidateInductionTests(unittest.TestCase):
    def setUp(self):
        self.training = (
            InputOutputExample(1, "B"),
            InputOutputExample(2, "A"),
            InputOutputExample(4, "A"),
        )

    def test_induces_multiple_fitting_rule_families_from_observations(self):
        rules = induce_candidate_rules(self.training, max_modulus=2)
        self.assertEqual(
            {rule.rule_id for rule in rules},
            {"modulo-2", "threshold-1"},
        )
        self.assertTrue(all(rule.training_example_count == 3 for rule in rules))

    def test_induced_rules_make_different_held_out_prediction(self):
        rules = induce_candidate_rules(self.training, max_modulus=2)
        by_id = {rule.rule_id: rule for rule in rules}
        self.assertEqual(by_id["modulo-2"].predict(3), "B")
        self.assertEqual(by_id["threshold-1"].predict(3), "A")

    def test_test_proposal_is_derived_from_candidate_predictions(self):
        rules = induce_candidate_rules(self.training, max_modulus=2)
        proposals = derive_discriminating_proposals(
            rules, (("probe-3", 3),), question_id="numeric-rule"
        )
        self.assertEqual(len(proposals), 1)
        self.assertEqual(
            dict(proposals[0].predictions),
            {"modulo-2": "B", "threshold-1": "A"},
        )

    def test_non_discriminating_probe_is_omitted(self):
        rules = induce_candidate_rules(self.training, max_modulus=2)
        proposals = derive_discriminating_proposals(
            rules, (("probe-6", 6),), question_id="numeric-rule"
        )
        self.assertEqual(proposals, ())

    def test_conflicting_training_examples_reject_modulo_candidate(self):
        rows = (
            InputOutputExample(1, "A"),
            InputOutputExample(3, "B"),
        )
        rules = induce_candidate_rules(rows, max_modulus=2)
        self.assertNotIn("modulo-2", {rule.rule_id for rule in rules})

    def test_invalid_and_duplicate_training_inputs_rejected(self):
        with self.assertRaises(ValueError):
            induce_candidate_rules(())
        with self.assertRaises(ValueError):
            induce_candidate_rules((
                InputOutputExample(1, "A"),
                InputOutputExample(1, "B"),
            ))
        with self.assertRaises(ValueError):
            induce_candidate_rules(self.training, max_modulus=1)

    def test_probe_ids_must_be_unique(self):
        rules = induce_candidate_rules(self.training, max_modulus=2)
        with self.assertRaises(ValueError):
            derive_discriminating_proposals(
                rules,
                (("same", 3), ("same", 5)),
                question_id="numeric-rule",
            )


if __name__ == "__main__":
    unittest.main()
