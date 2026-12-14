import unittest

from experiments.delayed_recall_sweep import (
    controlled_conditions,
    result_document,
    run_controlled_sweep,
)


class DelayedRecallSweepTests(unittest.TestCase):
    def test_four_factors_have_three_levels_each(self):
        conditions = controlled_conditions()
        self.assertEqual(len(conditions), 12)
        self.assertEqual(
            {item.factor for item in conditions},
            {"attention_capacity", "encoding_strength", "delay_ticks", "cue_strength"},
        )
        for factor in {item.factor for item in conditions}:
            self.assertEqual(sum(item.factor == factor for item in conditions), 3)

    def test_only_declared_factor_changes_within_each_group(self):
        conditions = controlled_conditions()
        fields = (
            "attention_capacity", "encoding_strength", "delay_ticks", "cue_strength",
        )
        for factor in {item.factor for item in conditions}:
            group = [item for item in conditions if item.factor == factor]
            for field in fields:
                values = {getattr(item, field) for item in group}
                if field == factor:
                    self.assertEqual(len(values), 3)
                else:
                    self.assertEqual(len(values), 1)

    def test_sweep_preserves_denominators_and_item_classification(self):
        rows = run_controlled_sweep()
        self.assertEqual(len(rows), 12)
        for row in rows:
            self.assertEqual(row.target_count, 4)
            self.assertEqual(row.correct_count + row.omission_count, row.target_count)
            self.assertEqual(row.false_recall_count, 0)
            self.assertEqual(row.recalled_count, row.correct_count)
            self.assertGreaterEqual(row.target_recall_rate, 0.0)
            self.assertLessEqual(row.target_recall_rate, 1.0)

    def test_result_document_is_machine_readable_and_explicit(self):
        document = result_document(run_controlled_sweep())
        self.assertEqual(document["trial_count"], 12)
        self.assertIn("target_count", document["rows"][0])
        self.assertIn("recalled_count", document["rows"][0])
        self.assertIn("false_recall_count", document["rows"][0])
        self.assertIn("target_recall_rate", document["denominator_definitions"])


if __name__ == "__main__":
    unittest.main()
