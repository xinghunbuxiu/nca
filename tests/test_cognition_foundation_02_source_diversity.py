import unittest

from experiments.run_cognition_foundation_02_source_diversity import (
    SEED, SOURCE_COUNT, SOURCE_SUPPORT_THRESHOLDS, _motif_bank, make_split, score,
)


class CognitionFoundation02SourceDiversityTests(unittest.TestCase):
    def test_each_observation_has_source_provenance(self):
        rows, gold = make_split(SEED + 1, 24, _motif_bank(SEED), "train")
        self.assertEqual(len({row.source_id for row in rows}), SOURCE_COUNT)
        self.assertEqual(len(gold), 96)

    def test_source_threshold_sweep_covers_all_source_counts(self):
        self.assertEqual(SOURCE_SUPPORT_THRESHOLDS, tuple(range(1, SOURCE_COUNT + 1)))

    def test_high_source_threshold_cannot_increase_candidate_count(self):
        rows, gold = make_split(SEED + 1, 48, _motif_bank(SEED), "train")
        loose = score(rows, gold, 2)
        strict = score(rows, gold, SOURCE_COUNT)
        self.assertLessEqual(strict["candidate_count"], loose["candidate_count"])
        self.assertLessEqual(strict["predicted_occurrence_count"], loose["predicted_occurrence_count"])


if __name__ == "__main__":
    unittest.main()
