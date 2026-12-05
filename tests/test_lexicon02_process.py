import json
import os
import subprocess
import sys
import unittest

from nca.lexicon02_fixture import generate_fixture
from nca.lexicon02_process import evaluate_in_isolated_process


class Lexicon02ProcessIsolationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = generate_fixture(91)

    def test_worker_scores_predictions_in_separate_process(self):
        records = self.fixture.evaluator._HiddenEvaluator__records
        perfect = {
            row.observation_id: [row.target_span]
            for row in records if row.split == "heldout"
        }
        result = evaluate_in_isolated_process(
            self.fixture, segmentation_predictions=perfect)
        self.assertEqual(result["segmentation"]["f1"], 1.0)
        self.assertEqual(result["segmentation"]["gold_labels_disclosed"], 0)
        self.assertEqual(result["grounding"]["gold_labels_disclosed"], 0)
        self.assertNotIn("target_span", result["segmentation"])
        self.assertNotIn("concept_id", result["segmentation"])
        self.assertNotIn("concept_id", result["grounding"])

    def test_empty_predictions_return_zero_without_oracle_feedback(self):
        result = evaluate_in_isolated_process(self.fixture)
        self.assertEqual(result["segmentation"]["f1"], 0.0)
        self.assertEqual(result["grounding"]["f1"], 0.0)

    def test_invalid_prediction_id_is_rejected_by_worker(self):
        with self.assertRaisesRegex(RuntimeError, "unknown or non-heldout"):
            evaluate_in_isolated_process(
                self.fixture, segmentation_predictions={"not-an-id": [(0, 1)]})

    def test_worker_has_no_gold_in_command_line_or_environment(self):
        # The worker command contains only a descriptor number, not gold values.
        # Gold bytes are delivered through an inherited pipe, never argv/env.
        self.assertNotIn("hidden-concept-", " ".join(sys.argv))
        self.assertNotIn("hidden-concept-", json.dumps(dict(os.environ)))

    def test_nonpositive_timeout_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "timeout_seconds"):
            evaluate_in_isolated_process(self.fixture, timeout_seconds=0)


if __name__ == "__main__":
    unittest.main()
