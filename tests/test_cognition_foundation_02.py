import unittest

from experiments.run_cognition_foundation_02 import (
    SEED, SUPPORT_THRESHOLDS, _motif_bank, make_split, score,
)


class CognitionFoundation02EvaluatorTests(unittest.TestCase):
    def test_generator_keeps_gold_spans_outside_observations(self):
        motifs = _motif_bank(SEED)
        rows, gold = make_split(SEED + 1, 12, motifs, "train")
        self.assertEqual(len(rows), 12)
        self.assertTrue(gold)
        self.assertFalse(any(hasattr(row, "labels") for row in rows))
        for oid, start, end, motif in gold:
            source = next(row for row in rows if row.observation_id == oid)
            self.assertEqual(source.content[start:end], motif)

    def test_candidate_scorer_recovers_repeated_synthetic_motifs(self):
        motifs = _motif_bank(SEED)
        rows, gold = make_split(SEED + 1, 48, motifs, "train")
        result = score(rows, gold)
        self.assertEqual(result["recall"], 1.0)
        self.assertGreater(result["true_positive_occurrence_count"], 0)

    def test_support_threshold_sweep_is_explicit(self):
        self.assertEqual(SUPPORT_THRESHOLDS, (2, 3, 4, 5, 6))

    def test_heldout_uses_distinct_observation_ids_and_seed(self):
        motifs = _motif_bank(SEED)
        train, _ = make_split(SEED + 1, 12, motifs, "train")
        heldout, _ = make_split(SEED + 2, 12, motifs, "heldout")
        self.assertTrue({x.observation_id for x in train}.isdisjoint(
            {x.observation_id for x in heldout}
        ))
        self.assertNotEqual(train[0].content, heldout[0].content)


if __name__ == "__main__":
    unittest.main()
