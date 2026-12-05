import unittest
from nca.segmentation08_drift_audit import run_transfer_drift_audit


class Segmentation08TransferDriftTests(unittest.TestCase):
    def _run(self, target_answers, gold, count=6):
        calibration = []
        for source, correct, total in (("stable", 9, 10), ("degraded", 10, 10), ("improved", 2, 10)):
            for i in range(total):
                answer = "UNIT" if i < correct else "NOT_UNIT"
                calibration.append({"record_id": f"cal-{source}-{i}", "source_id": source,
                                    "predicted": answer, "adjudicated": "UNIT"})
        targets = []
        for i in range(count):
            targets.append({"target_id": f"target-{i}", "context_id": f"target-family-{i}",
                "raw_text": f"raw-{i}", "responses": [
                    {"source_id": source, "response": target_answers[source][i]}
                    for source in ("stable", "degraded", "improved")]})
        return run_transfer_drift_audit(
            calibration, {"stable": "g1", "degraded": "g2", "improved": "g3"},
            [f"cal-family-{i}" for i in range(30)], targets,
            {f"target-{i}": gold[i] for i in range(count)})

    def test_stable_source_transfer_has_no_large_gap(self):
        answers = {s: ["UNIT"] * 6 for s in ("stable", "degraded", "improved")}
        result = self._run(answers, ["UNIT"] * 6)
        audit = result["transfer_audit"]["source_transfer_audit"]
        self.assertEqual(audit["stable"]["audit_status"], "NO_LARGE_GAP_OBSERVED")

    def test_degraded_source_is_visible_only_to_retrospective_evaluator(self):
        answers = {"stable": ["UNIT"] * 6, "degraded": ["NOT_UNIT"] * 6,
                   "improved": ["UNIT"] * 6}
        result = self._run(answers, ["UNIT"] * 6)
        audit = result["transfer_audit"]["source_transfer_audit"]
        self.assertEqual(audit["degraded"]["audit_status"], "TARGET_BELOW_CALIBRATION")
        self.assertNotIn("target_gold", result["target_public_payload"])

    def test_improved_source_is_not_mislabelled_as_degraded(self):
        answers = {"stable": ["UNIT"] * 6, "degraded": ["UNIT"] * 6,
                   "improved": ["UNIT"] * 6}
        result = self._run(answers, ["UNIT"] * 6)
        audit = result["transfer_audit"]["source_transfer_audit"]
        self.assertEqual(audit["improved"]["audit_status"], "TARGET_ABOVE_CALIBRATION")

    def test_small_target_sample_warns_instead_of_strong_claim(self):
        answers = {s: ["UNIT"] * 3 for s in ("stable", "degraded", "improved")}
        result = self._run(answers, ["UNIT"] * 3, count=3)
        audit = result["transfer_audit"]["source_transfer_audit"]
        self.assertEqual(audit["degraded"]["audit_status"], "INSUFFICIENT_TARGET_SAMPLE")

    def test_evaluator_returns_aggregate_only_and_gold_never_reaches_target(self):
        answers = {s: ["UNIT"] * 6 for s in ("stable", "degraded", "improved")}
        result = self._run(answers, ["UNIT"] * 6)
        self.assertTrue(result["boundary_audit"]["target_gold_sent_only_to_evaluator"])
        self.assertFalse(result["boundary_audit"]["target_gold_in_target_payload"])
        self.assertFalse(result["transfer_audit"]["per_example_correctness_returned"])
        self.assertNotIn("target_gold", result["target_public_payload"])

    def test_target_stream_cannot_change_calibration_posterior(self):
        answers = {s: ["UNIT"] * 6 for s in ("stable", "degraded", "improved")}
        first = self._run(answers, ["UNIT"] * 6)
        changed = {s: ["NOT_UNIT"] * 6 for s in answers}
        second = self._run(changed, ["UNIT"] * 6)
        self.assertEqual(first["calibration_result"], second["calibration_result"])

    def test_correlated_sources_are_flagged_not_assumed_independent(self):
        calibration = [{"record_id": "c1", "source_id": "a", "predicted": "UNIT", "adjudicated": "UNIT"}]
        targets = [{"target_id": "t1", "context_id": "tf1", "raw_text": "甲",
                    "responses": [{"source_id": "a", "response": "UNIT"},
                                  {"source_id": "b", "response": "UNIT"}]}]
        result = run_transfer_drift_audit(calibration, {"a": "same", "b": "same"},
            ["cf1"], targets, {"t1": "UNIT"})
        self.assertIn("Do not multiply likelihoods", result["calibration_result"]["aggregation_warning"])

    def test_target_ids_and_contexts_remain_disjoint(self):
        answers = {s: ["UNIT"] * 6 for s in ("stable", "degraded", "improved")}
        result = self._run(answers, ["UNIT"] * 6)
        self.assertTrue(result["boundary_audit"]["calibration_ids_disjoint"])
        self.assertTrue(result["boundary_audit"]["context_families_disjoint"])


if __name__ == "__main__":
    unittest.main()
