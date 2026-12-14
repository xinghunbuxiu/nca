import unittest

from nca.attention import AttentionSelector, AttentionSignal
from nca.delayed_recall_experiment import run_delayed_recall_trial


class DelayedRecallExperimentTests(unittest.TestCase):
    def setUp(self):
        self.selector = AttentionSelector()

    def test_end_to_end_report_uses_only_attended_encoded_signals(self):
        result = run_delayed_recall_trial(
            trial_id="trial-a",
            signals=(
                AttentionSignal("target-a", "visual", 1.0, 1.0),
                AttentionSignal("target-b", "visual", 0.1, 0.1),
                AttentionSignal("distractor-c", "audio", 0.2, 0.2),
            ),
            target_signal_ids=("target-a", "target-b"),
            presentation_tick=1,
            recall_tick=11,
            attention_selector=self.selector,
            attention_capacity=1.0,
            encoding_strength=0.8,
            cue_signature=("target-a",),
            memory_decay_rate=0.0,
        )
        self.assertEqual(result.attention.attended[0].signal_id, "target-a")
        self.assertEqual(result.report.recalled_signal_ids, ("target-a",))
        self.assertEqual(result.evaluation.correct_count, 1)
        self.assertEqual(result.evaluation.omission_count, 1)
        self.assertEqual(result.evaluation.false_recall_count, 0)
        self.assertNotIn("target-b", result.individual_ledger_json)
        self.assertNotIn("distractor-c", result.individual_ledger_json)
        self.assertNotIn("target-b", result.individual_memory_json)
        self.assertNotIn("distractor-c", result.individual_memory_json)

    def test_delayed_accessibility_can_cause_omission(self):
        result = run_delayed_recall_trial(
            trial_id="trial-b",
            signals=(AttentionSignal("target-a", "visual", 1.0, 1.0),),
            target_signal_ids=("target-a",),
            presentation_tick=0,
            recall_tick=100,
            attention_selector=self.selector,
            attention_capacity=1.0,
            encoding_strength=0.8,
            cue_signature=("target-a",),
            memory_decay_rate=0.1,
            cue_strength=0.0,
            minimum_candidate_score=0.1,
        )
        self.assertEqual(result.report.recalled_signal_ids, ())
        self.assertEqual(result.evaluation.omission_count, 1)

    def test_truth_is_not_needed_by_individual_facing_stages(self):
        result = run_delayed_recall_trial(
            trial_id="trial-c",
            signals=(AttentionSignal("target-a", "visual", 1.0, 1.0),),
            target_signal_ids=("target-a",),
            presentation_tick=0,
            recall_tick=1,
            attention_selector=self.selector,
            attention_capacity=1.0,
            encoding_strength=0.8,
            cue_signature=("target-a",),
            memory_decay_rate=0.0,
        )
        self.assertNotIn("target_signal_ids", result.individual_ledger_json)
        self.assertNotIn("stimulus_signal_ids", result.individual_ledger_json)
        self.assertEqual(result.evaluation.correct_count, 1)

    def test_rejects_targets_not_in_presented_stimulus(self):
        with self.assertRaises(ValueError):
            run_delayed_recall_trial(
                trial_id="trial-invalid",
                signals=(AttentionSignal("a", "visual", 1.0, 1.0),),
                target_signal_ids=("hidden",),
                presentation_tick=0,
                recall_tick=1,
                attention_selector=self.selector,
                attention_capacity=1.0,
                encoding_strength=0.8,
                cue_signature=("a",),
            )


if __name__ == "__main__":
    unittest.main()
