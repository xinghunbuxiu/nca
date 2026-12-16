import unittest
from experiments.prediction_discrepancy_123 import PredictionTrial, assess_prediction_discrepancies

def trial(identifier, **overrides):
    values = dict(trial_id=identifier, predicted_context="table", observed_context="table",
        predicted_action="push", observed_action="push", predicted_cues=("round",),
        observed_cues=("round",), predicted_outcome="moves", observed_outcome="moves")
    values.update(overrides)
    return PredictionTrial(**values)

class PredictionDiscrepancy123Tests(unittest.TestCase):
    def test_fully_matched_trial_and_outcome(self):
        row = assess_prediction_discrepancies((trial("a"),)).assessments[0]
        self.assertEqual(row.status, "outcome_match")
        self.assertFalse(row.revision_warranted)

    def test_context_change_is_reported_separately(self):
        row = assess_prediction_discrepancies((trial("a", observed_context="soft", observed_outcome="stays"),)).assessments[0]
        self.assertEqual(row.status, "premise_shift_outcome_mismatch")
        self.assertEqual([x.dimension for x in row.premise_differences], ["context"])

    def test_action_change_is_not_misdiagnosed_as_concept_failure(self):
        row = assess_prediction_discrepancies((trial("a", observed_action="lift", observed_outcome="stays"),)).assessments[0]
        self.assertEqual([x.dimension for x in row.premise_differences], ["action"])
        self.assertFalse(row.revision_warranted)

    def test_cue_change_is_reported_without_claiming_causal_effect(self):
        row = assess_prediction_discrepancies((trial("a", observed_cues=("rough",), observed_outcome="stays"),)).assessments[0]
        self.assertEqual([x.dimension for x in row.premise_differences], ["cues"])
        self.assertIn("cannot be localized", row.interpretation)

    def test_matched_premises_but_wrong_outcome_challenges_prediction(self):
        row = assess_prediction_discrepancies((trial("a", observed_outcome="stays"),)).assessments[0]
        self.assertEqual(row.status, "outcome_mismatch_under_matched_recorded_premises")
        self.assertFalse(row.revision_warranted)
        self.assertIn("hidden or stochastic", row.interpretation)

    def test_multiple_premise_shifts_are_all_preserved(self):
        row = assess_prediction_discrepancies((trial("a", observed_context="floor", observed_action="pull", observed_cues=("rough",), observed_outcome="stays"),)).assessments[0]
        self.assertEqual([x.dimension for x in row.premise_differences], ["context", "action", "cues"])

    def test_outcome_can_match_even_when_premises_shift(self):
        row = assess_prediction_discrepancies((trial("a", observed_context="floor"),)).assessments[0]
        self.assertEqual(row.status, "premise_shift_outcome_match")

    def test_duplicate_trial_ids_and_empty_input_rejected(self):
        with self.assertRaises(ValueError): assess_prediction_discrepancies(())
        with self.assertRaises(ValueError): assess_prediction_discrepancies((trial("same"), trial("same")))

    def test_cue_order_does_not_create_false_difference(self):
        row = assess_prediction_discrepancies((trial("a", predicted_cues=("round","red"), observed_cues=("red","round")),)).assessments[0]
        self.assertEqual(row.status, "outcome_match")
        self.assertEqual(row.premise_differences, ())

    def test_invalid_trial_fields_rejected(self):
        with self.assertRaises(ValueError): trial("a", observed_context=" ")
        with self.assertRaises(ValueError): trial("a", predicted_cues=("round","round"))

if __name__ == "__main__":
    unittest.main()
