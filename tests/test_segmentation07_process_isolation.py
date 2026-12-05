import unittest

from nca.segmentation07_process import run_calibration_target_separation
from nca.segmentation07_target_worker import validate_target_payload
from nca.segmentation07_target_worker import main as target_worker_main


class Segmentation07IsolationTests(unittest.TestCase):
    def setUp(self):
        self.calibration = [
            {"record_id": "cal-1", "source_id": "A", "predicted": "UNIT", "adjudicated": "UNIT"},
            {"record_id": "cal-2", "source_id": "A", "predicted": "NOT_UNIT", "adjudicated": "UNIT"},
            {"record_id": "cal-3", "source_id": "B", "predicted": "UNIT", "adjudicated": "UNIT"},
        ]
        self.groups = {"A": "cohort-x", "B": "cohort-x"}
        self.targets = [
            {"target_id": "target-1", "context_id": "target-context-1", "raw_text": "甲乙",
             "responses": [{"source_id": "A", "response": "UNIT"},
                           {"source_id": "B", "response": "NOT_UNIT"}]},
            {"target_id": "target-2", "context_id": "target-context-2", "raw_text": "丙丁",
             "responses": [{"source_id": "A", "response": "UNSURE"}]},
        ]

    def test_calibration_labels_absent_from_target_process_payload(self):
        result = run_calibration_target_separation(
            self.calibration, self.groups, ["cal-context-1", "cal-context-2", "cal-context-3"],
            self.targets,
        )
        payload = result["target_public_payload"]
        self.assertNotIn("adjudicated", str(payload))
        self.assertNotIn("calibration_records", payload)
        self.assertNotIn("cal-1", str(payload))
        self.assertEqual(payload["source_reliability"]["source_estimates"]["A"]["posterior_alpha"], 2.0)
        self.assertFalse(result["boundary_audit"]["calibration_labels_in_target_payload"])

    def test_target_labels_and_canary_metadata_rejected(self):
        bad = [dict(self.targets[0], target_gold="UNIT")]
        with self.assertRaisesRegex(ValueError, "context families overlap|private"):
            run_calibration_target_separation(self.calibration, self.groups,
                ["cal-context-1"], bad)

    def test_calibration_and_target_ids_must_be_disjoint(self):
        bad = [dict(self.targets[0], target_id="cal-1")]
        with self.assertRaisesRegex(ValueError, "identifiers overlap"):
            run_calibration_target_separation(self.calibration, self.groups,
                ["cal-context-1"], bad)

    def test_calibration_and_target_context_families_must_be_disjoint(self):
        bad = [dict(self.targets[0], context_id="cal-context-1")]
        with self.assertRaisesRegex(ValueError, "context families overlap"):
            run_calibration_target_separation(self.calibration, self.groups,
                ["cal-context-1"], bad)

    def test_target_stream_cannot_update_calibration_posterior(self):
        first = run_calibration_target_separation(
            self.calibration, self.groups, ["cal-context-1"], self.targets,
        )
        changed_targets = [dict(self.targets[0], responses=[
            {"source_id": "A", "response": "NOT_UNIT"},
            {"source_id": "B", "response": "NOT_UNIT"}])]
        second = run_calibration_target_separation(
            self.calibration, self.groups, ["cal-context-1"], changed_targets,
        )
        self.assertEqual(first["calibration_result"], second["calibration_result"])

    def test_target_disagreement_and_unsure_are_not_majority_voted(self):
        result = run_calibration_target_separation(
            self.calibration, self.groups, ["cal-context-1"], self.targets,
        )
        observations = result["target_result"]["observations"]
        self.assertEqual(observations[0]["status"], "CONFLICT")
        self.assertEqual(observations[1]["status"], "UNKNOWN")
        self.assertFalse(result["target_result"]["majority_vote_used"])

    def test_uncalibrated_source_is_preserved_as_uncalibrated(self):
        calibration = self.calibration[:1]
        result = run_calibration_target_separation(
            calibration, self.groups, ["cal-context-1"], self.targets[:1],
        )
        b = result["target_result"]["observations"][0]["response_pattern"][1]
        self.assertEqual(b["calibration_status"], "UNCALIBRATED")

    def test_target_worker_rejects_extra_hidden_fields(self):
        # Exercise the strict worker schema without invoking stdin.
        payload = {"schema_version": 1, "target_observations": [{"target_id": "t",
            "context_id": "c", "raw_text": "甲", "responses": [], "adjudicated": "x"}],
            "source_reliability": {"method": "BETA_BINOMIAL_PER_SOURCE",
            "source_estimates": {}, "group_sizes": {}}}
        with self.assertRaisesRegex(ValueError, "forbidden"):
            validate_target_payload(payload)

    def test_invalid_response_source_and_timeout_rejected(self):
        bad = [dict(self.targets[0], responses=[{"source_id": "UNKNOWN", "response": "UNIT"}])]
        with self.assertRaisesRegex(RuntimeError, "unknown source"):
            run_calibration_target_separation(self.calibration, self.groups,
                ["cal-context-1"], bad)
        with self.assertRaisesRegex(ValueError, "positive"):
            run_calibration_target_separation(self.calibration, self.groups,
                ["cal-context-1"], self.targets, timeout_seconds=0)


if __name__ == "__main__":
    unittest.main()
