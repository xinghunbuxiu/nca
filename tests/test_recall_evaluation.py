import unittest

from nca.attention import AttentionResult, AttendedSignal
from nca.attentional_encoding import encode_attended_signals
from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility
from nca.recall_evaluation import (
    ExperimentGroundTruth, RecallItemStatus, evaluate_delayed_recall,
)


class DelayedRecallEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.truth = ExperimentGroundTruth(
            trial_id="trial-1",
            stimulus_signal_ids=("target-a", "target-b", "distractor-c"),
            target_signal_ids=("target-a", "target-b"),
            presentation_tick=2,
        )

    def test_correct_omission_and_false_recall_are_separate(self):
        result = evaluate_delayed_recall(
            self.truth, ("target-a", "distractor-c", "invented-x"), recall_tick=12
        )
        self.assertEqual(result.target_count, 2)
        self.assertEqual(result.recalled_count, 3)
        self.assertEqual(result.correct_count, 1)
        self.assertEqual(result.omission_count, 1)
        self.assertEqual(result.false_recall_count, 2)
        self.assertEqual(result.target_recall_rate, 0.5)
        self.assertAlmostEqual(result.recall_precision, 1 / 3)
        self.assertEqual(
            [item.status for item in result.item_results],
            [RecallItemStatus.CORRECT, RecallItemStatus.OMISSION,
             RecallItemStatus.FALSE_RECALL, RecallItemStatus.FALSE_RECALL],
        )

    def test_unattended_true_item_is_omission_not_false_recall(self):
        result = evaluate_delayed_recall(self.truth, ("target-a",), recall_tick=3)
        self.assertEqual(result.omission_count, 1)
        self.assertEqual(result.false_recall_count, 0)

    def test_empty_recall_counts_all_targets_as_omissions(self):
        result = evaluate_delayed_recall(self.truth, (), recall_tick=3)
        self.assertEqual(result.correct_count, 0)
        self.assertEqual(result.omission_count, 2)
        self.assertEqual(result.false_recall_count, 0)
        self.assertEqual(result.recall_precision, 0.0)

    def test_ground_truth_is_not_written_to_individual_memory(self):
        ledger = EpisodeLedger()
        ledger.append(
            event_id="episode",
            event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={"observed": ["target-a"]},
        )
        memory = MemoryAccessibility(ledger)
        attention = AttentionResult(
            1.0, 1.0, (AttendedSignal("target-a", "visual", 1.0, 1.0),),
            ("target-b", "distractor-c"),
        )
        encode_attended_signals(memory, "episode", attention, tick=2, encoding_strength=0.8)
        serialized_individual_state = ledger.to_json() + memory.to_json()
        self.assertNotIn("target-b", serialized_individual_state)
        self.assertNotIn("distractor-c", serialized_individual_state)
        # The experimenter can evaluate after the individual's answer exists.
        result = evaluate_delayed_recall(self.truth, ("target-a",), recall_tick=12)
        self.assertEqual(result.omission_count, 1)

    def test_rejects_non_delayed_or_invalid_recall(self):
        with self.assertRaises(ValueError):
            evaluate_delayed_recall(self.truth, (), recall_tick=1)
        with self.assertRaises(ValueError):
            evaluate_delayed_recall(self.truth, ("target-a", "target-a"), recall_tick=3)
        with self.assertRaises(TypeError):
            evaluate_delayed_recall(self.truth, "target-a", recall_tick=3)

    def test_ground_truth_rejects_targets_not_in_stimulus(self):
        with self.assertRaises(ValueError):
            ExperimentGroundTruth("bad", ("a",), ("b",), 0)


if __name__ == "__main__":
    unittest.main()
