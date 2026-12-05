import json
import unittest

from nca.lexicon02_fixture import generate_fixture
from nca.lexicon02_learner_process import (
    build_public_learner_payload, run_protocol_probe,
)


class Lexicon02LearnerProcessTests(unittest.TestCase):
    def setUp(self):
        self.fixture = generate_fixture(101)

    def test_public_payload_contains_only_raw_observations(self):
        payload = build_public_learner_payload(self.fixture)
        self.assertEqual(set(payload), {
            "schema_version", "training_observations", "heldout_observations"})
        encoded = json.dumps(payload, ensure_ascii=False)
        for forbidden in ("hidden-concept-", "train-template-", "heldout-template-",
                          "target_span", "family_id", "concept_id", '"split"'):
            self.assertNotIn(forbidden, encoded)

    def test_probe_runs_in_separate_process_with_public_payload_only(self):
        result = run_protocol_probe(self.fixture)
        probe = result["probe_result"]
        self.assertTrue(probe["schema_valid"])
        self.assertEqual(probe["training_count"], 16)
        self.assertEqual(probe["heldout_count"], 12)
        self.assertEqual(len(probe["predictions"]), 12)
        self.assertEqual(probe["unexpected_extra_fds"], [])
        self.assertNotIn("target_span", json.dumps(probe))
        self.assertNotIn("concept_id", json.dumps(probe))

    def test_probe_does_not_claim_learning(self):
        result = run_protocol_probe(self.fixture)
        self.assertTrue(all(spans == [] for spans in result["probe_result"]["predictions"].values()))

    def test_nonpositive_timeout_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "timeout_seconds"):
            run_protocol_probe(self.fixture, timeout_seconds=0)


if __name__ == "__main__":
    unittest.main()
