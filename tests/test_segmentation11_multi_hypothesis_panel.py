import copy
import unittest

from experiments.segmentation11_generator_adapter import run_common_input_diagnostic
from experiments.segmentation11_multi_hypothesis_panel import (
    MultiHypothesisPanelError,
    evaluate_inventory_panel,
    make_inventory_submission,
    prepare_inventory_panel,
    prepare_inventory_resolution_packet,
)


class Segmentation11MultiHypothesisPanelTests(unittest.TestCase):
    def setUp(self):
        training = {
            "tr-1": "我看山海风来到海边",
            "tr-2": "听说山海风吹过山谷",
            "tr-3": "远处山海风记录远方",
            "tr-4": "山海与海风形成山海风景",
        }
        targets = {
            "target-real": "山海风铃来到远方",
            "target-empty": "龘龘龘",
        }
        self.diagnostic = run_common_input_diagnostic(
            training, targets,
            b_min_occurrences=2,
            b_min_distinct_observations=2,
            b_min_left_context_diversity=1,
            b_min_right_context_diversity=1,
        )
        self.prepared = prepare_inventory_panel(
            diagnostic=self.diagnostic,
            reviewer_ids=["reviewer-1", "reviewer-2"],
            third_reviewer_id="reviewer-3",
            protocol_version="inventory-review-01",
            randomization_seed=17,
        )

    def _submission(self, reviewer, decision):
        packet = self.prepared["reviewer_packets"][reviewer]
        responses = {}
        for target in packet["targets"]:
            responses[target["target_id"]] = {
                hypothesis["hypothesis_id"]: {
                    "decision": decision,
                    "rationale": "依据当前上下文判断该跨度的边界。",
                }
                for hypothesis in target["hypotheses"]
            }
        return make_inventory_submission(packet=packet, responses=responses)

    def test_blind_packets_hide_method_identity_and_keep_empty_targets(self):
        for packet in self.prepared["reviewer_packets"].values():
            self.assertEqual(len(packet["targets"]), 2)
            self.assertFalse(any("method_membership" in str(row) for row in packet["targets"]))
            empty = [row for row in packet["targets"] if row["text"] == "龘龘龘"]
            self.assertEqual(len(empty), 1)
            self.assertEqual(empty[0]["hypotheses"], [])
        self.assertIn("method_membership", str(self.prepared["evaluator_private_manifest"]))

    def test_same_span_is_reviewed_once_but_keeps_both_provenance(self):
        shared = []
        private = self.prepared["evaluator_private_manifest"]
        for target in private["targets"].values():
            for provenance in target["hypotheses"].values():
                if provenance["method_membership"] == ["A", "B"]:
                    shared.append(provenance)
        self.assertTrue(shared)

    def test_empty_inventory_requires_empty_decision_map(self):
        packet = self.prepared["reviewer_packets"]["reviewer-1"]
        empty_target = next(row for row in packet["targets"] if row["text"] == "龘龘龘")
        submission = self._submission("reviewer-1", "UNIT")
        self.assertIn(empty_target["target_id"], {
            row["target_id"] for row in submission["responses"]
        })
        response = next(row for row in submission["responses"]
                        if row["target_id"] == empty_target["target_id"])
        self.assertEqual(response["decisions"], [])

    def test_primary_agreement_is_not_promoted_to_reference(self):
        submissions = [
            self._submission("reviewer-1", "UNIT"),
            self._submission("reviewer-2", "UNIT"),
        ]
        result = evaluate_inventory_panel(
            prepared=self.prepared, primary_submissions=submissions
        )
        self.assertEqual(result["adjudicated_reference_count"], 0)
        for target in result["targets"].values():
            for hypothesis in target["hypotheses"].values():
                self.assertTrue(hypothesis["primary_agreement"])
                self.assertEqual(hypothesis["reference_status"], "NOT_PROMOTED")

    def test_no_disagreement_produces_empty_third_party_packet(self):
        submissions = [
            self._submission("reviewer-1", "UNIT"),
            self._submission("reviewer-2", "UNIT"),
        ]
        resolution_packet = prepare_inventory_resolution_packet(
            prepared=self.prepared, primary_submissions=submissions
        )
        self.assertEqual(resolution_packet["targets"], [])
        third = make_inventory_submission(packet=resolution_packet, responses={})
        result = evaluate_inventory_panel(
            prepared=self.prepared,
            primary_submissions=submissions,
            resolution_submission=third,
        )
        self.assertEqual(result["disputed_hypothesis_count"], 0)
        for target in result["targets"].values():
            for hypothesis in target["hypotheses"].values():
                self.assertEqual(
                    hypothesis["status"], "PANEL_AGREEMENT_NOT_REFERENCE"
                )
                self.assertIsNone(hypothesis["third_party_disposition"])

    def test_third_reviewer_sees_only_disputed_hypotheses(self):
        submissions = [
            self._submission("reviewer-1", "UNIT"),
            self._submission("reviewer-2", "NOT_UNIT"),
        ]
        resolution_packet = prepare_inventory_resolution_packet(
            prepared=self.prepared, primary_submissions=submissions
        )
        self.assertEqual(resolution_packet["packet_type"],
                         "THIRD_PARTY_INVENTORY_RESOLUTION")
        self.assertTrue(resolution_packet["targets"])
        self.assertNotIn("primary_submissions", str(resolution_packet))
        responses = {}
        for target in resolution_packet["targets"]:
            responses[target["target_id"]] = {
                hypothesis["hypothesis_id"]: {
                    "decision": "AMBIGUOUS",
                    "rationale": "当前证据不足以确定唯一边界。",
                } for hypothesis in target["hypotheses"]
            }
        third = make_inventory_submission(packet=resolution_packet, responses=responses)
        result = evaluate_inventory_panel(
            prepared=self.prepared,
            primary_submissions=submissions,
            resolution_submission=third,
        )
        self.assertEqual(result["adjudicated_reference_count"], 0)
        for target in result["targets"].values():
            for hypothesis in target["hypotheses"].values():
                self.assertEqual(hypothesis["status"], "AMBIGUOUS_PRESERVED")

    def test_missing_hypothesis_decision_is_rejected(self):
        packet = self.prepared["reviewer_packets"]["reviewer-1"]
        responses = {
            row["target_id"]: {
                hyp["hypothesis_id"]: {
                    "decision": "UNIT", "rationale": "可判断。"
                } for hyp in row["hypotheses"]
            } for row in packet["targets"]
        }
        target_id = next(row["target_id"] for row in packet["targets"]
                         if row["hypotheses"])
        responses[target_id] = {}
        with self.assertRaisesRegex(MultiHypothesisPanelError, "every hypothesis"):
            make_inventory_submission(packet=packet, responses=responses)

    def test_tampered_method_output_digest_is_rejected(self):
        diagnostic = copy.deepcopy(self.diagnostic)
        diagnostic["methods"][0]["outputs"]["target-real"].append(
            {"start": 0, "end": 1, "surface": "错"}
        )
        with self.assertRaisesRegex(MultiHypothesisPanelError, "output digest"):
            prepare_inventory_panel(
                diagnostic=diagnostic,
                reviewer_ids=["r1", "r2"],
                third_reviewer_id="r3",
                protocol_version="v1",
                randomization_seed=1,
            )

    def test_packet_mutation_is_rejected_before_submission(self):
        packet = copy.deepcopy(self.prepared["reviewer_packets"]["reviewer-1"])
        packet["targets"][0]["text"] += "篡改"
        responses = {
            row["target_id"]: {
                hyp["hypothesis_id"]: {
                    "decision": "UNIT", "rationale": "可判断。"
                } for hyp in row["hypotheses"]
            } for row in packet["targets"]
        }
        with self.assertRaisesRegex(MultiHypothesisPanelError, "packet digest"):
            make_inventory_submission(packet=packet, responses=responses)

    def test_method_missing_target_inventory_is_rejected(self):
        diagnostic = copy.deepcopy(self.diagnostic)
        diagnostic["methods"][0]["outputs"].pop("target-empty")
        diagnostic["methods"][0]["output_sha256"] = __import__("hashlib").sha256(
            __import__("json").dumps(
                diagnostic["methods"][0]["outputs"], ensure_ascii=False,
                sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
        ).hexdigest()
        with self.assertRaisesRegex(MultiHypothesisPanelError, "exactly one inventory"):
            prepare_inventory_panel(
                diagnostic=diagnostic,
                reviewer_ids=["r1", "r2"],
                third_reviewer_id="r3",
                protocol_version="v1",
                randomization_seed=1,
            )


if __name__ == "__main__":
    unittest.main()
