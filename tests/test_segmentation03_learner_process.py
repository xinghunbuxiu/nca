import sys
import unittest

from nca.segmentation03_learner_process import (
    build_public_proposal_payload, run_proposal_learner,
)


class Segmentation03LearnerProcessTests(unittest.TestCase):
    def setUp(self):
        self.observations = {
            "obs-b": "山海风铃",
            "obs-a": "远方星河岸",
        }

    def test_payload_contains_only_public_observations_and_digest(self):
        payload = build_public_proposal_payload(self.observations)
        self.assertEqual(set(payload), {"schema_version", "input_digest", "observations"})
        self.assertEqual(
            set(payload["observations"][0]), {"observation_id", "text"}
        )
        self.assertEqual(
            [row["observation_id"] for row in payload["observations"]],
            ["obs-a", "obs-b"],
        )

    def test_probe_runs_as_separate_process_and_empty_proposal_is_valid(self):
        result = run_proposal_learner(
            self.observations,
            [sys.executable, "-m", "nca.segmentation03_learner_probe"],
        )
        self.assertEqual(result["process"]["returncode"], 0)
        self.assertTrue(result["validated_proposal"]["is_empty_proposal"])
        self.assertEqual(result["validated_proposal"]["candidate_count"], 0)


    def test_raw_text_proposer_runs_through_process_contract(self):
        observations = {
            "a": "我看山海风来到海边",
            "b": "听说山海风吹过山谷",
            "c": "远处山海风记录远方",
        }
        result = run_proposal_learner(
            observations,
            [sys.executable, "-m", "nca.segmentation03_candidate_proposer_worker"],
        )
        surfaces = {row["surface"] for row in result["validated_proposal"]["candidates"]}
        self.assertIn("山海风", surfaces)
        self.assertGreater(result["validated_proposal"]["occurrence_count"], 0)

    def test_invalid_output_is_rejected(self):
        command = [
            sys.executable, "-c",
            "import sys; sys.stdout.write('{not-json')",
        ]
        with self.assertRaisesRegex(RuntimeError, "invalid JSON"):
            run_proposal_learner(self.observations, command)

    def test_nonzero_exit_is_rejected(self):
        command = [sys.executable, "-c", "import sys; sys.exit(7)"]
        with self.assertRaisesRegex(RuntimeError, "learner failed"):
            run_proposal_learner(self.observations, command)

    def test_timeout_is_reported(self):
        command = [sys.executable, "-c", "import time; time.sleep(1)"]
        with self.assertRaisesRegex(RuntimeError, "timed out"):
            run_proposal_learner(self.observations, command, timeout_seconds=0.05)

    def test_invalid_command_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "command"):
            run_proposal_learner(self.observations, "python -m probe")


if __name__ == "__main__":
    unittest.main()

# Process-boundary tests are intentionally protocol-only; no learner is implemented here.
