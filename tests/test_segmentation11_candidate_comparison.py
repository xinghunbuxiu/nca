import tempfile
import unittest

from experiments.segmentation11_candidate_comparison import (
    CandidateComparisonError,
    prepare_candidate_comparison,
    record_candidate_comparison_prepared,
    evaluate_candidate_comparison,
)
from experiments.segmentation11_reference_panel import (
    DurableReferencePanelLedger,
    make_submission,
    prepare_resolution_packet,
)

PAIRS = [
    {"pair_id": "p-01", "context": "原始句子：我今天去银行办业务。",
     "candidate_a": "我 / 今天 / 去 / 银行 / 办 / 业务",
     "candidate_b": "我今天 / 去 / 银行 / 办业务"},
    {"pair_id": "p-02", "context": "原始句子：研究生命起源需要证据。",
     "candidate_a": "研究 / 生命 / 起源 / 需要 / 证据",
     "candidate_b": "研究生 / 命 / 起源 / 需要 / 证据"},
]


class Segmentation11CandidateComparisonTests(unittest.TestCase):
    def prepare(self, seed=20261221):
        return prepare_candidate_comparison(
            pairs=PAIRS,
            reviewer_ids=["reviewer-a", "reviewer-b"],
            third_reviewer_id="reviewer-c",
            protocol_version="SEG11-PAIRED-AB-01",
            randomization_seed=seed,
        )

    def submissions(self, prepared, decisions_by_reviewer=None):
        decisions_by_reviewer = decisions_by_reviewer or {}
        result = []
        for reviewer in ("reviewer-a", "reviewer-b"):
            packet = prepared["reviewer_packets"][reviewer]
            decisions = decisions_by_reviewer.get(reviewer, {})
            responses = {}
            for item in packet["items"]:
                decision = decisions.get(item["item_id"], "UNIT")
                responses[item["item_id"]] = {
                    "decision": decision,
                    "rationale": "仅依据当前候选文本和所给上下文作出判断",
                }
            result.append(make_submission(packet=packet, responses=responses))
        return result

    def test_reviewer_packets_hide_candidate_labels_and_pair_ids(self):
        prepared = self.prepare()
        private_text = str(prepared["candidate_manifest"])
        for packet in prepared["reviewer_packets"].values():
            packet_text = str(packet)
            self.assertNotIn("candidate_a", packet_text)
            self.assertNotIn("candidate_b", packet_text)
            self.assertNotIn("p-01", packet_text)
            self.assertNotIn("p-02", packet_text)
            self.assertNotIn(prepared["candidate_manifest"]["manifest_sha256"], packet_text)
        self.assertIn("p-01", private_text)
        self.assertIn("candidate_a_item_id", private_text)

    def test_each_pair_maps_exactly_two_distinct_blind_items(self):
        prepared = self.prepare()
        panel_ids = set(prepared["evaluator_manifest"]["item_ids"])
        mapped = []
        for pair in prepared["candidate_manifest"]["pairs"]:
            self.assertNotEqual(pair["candidate_a_item_id"], pair["candidate_b_item_id"])
            mapped.extend([pair["candidate_a_item_id"], pair["candidate_b_item_id"]])
        self.assertEqual(set(mapped), panel_ids)
        self.assertEqual(len(mapped), len(panel_ids))

    def test_randomized_candidate_identity_mapping_is_reproducible_by_seed(self):
        first = self.prepare(7)
        second = self.prepare(7)
        third = self.prepare(8)
        self.assertEqual(first["candidate_manifest"], second["candidate_manifest"])
        self.assertNotEqual(
            [x["candidate_a_item_id"] for x in first["candidate_manifest"]["pairs"]],
            [x["candidate_a_item_id"] for x in third["candidate_manifest"]["pairs"]],
        )

    def test_duplicate_pair_ids_are_rejected(self):
        with self.assertRaisesRegex(CandidateComparisonError, "unique"):
            prepare_candidate_comparison(
                pairs=[PAIRS[0], PAIRS[0]],
                reviewer_ids=["a", "b"], third_reviewer_id="c",
                protocol_version="v1", randomization_seed=1,
            )

    def test_pairwise_evaluation_is_descriptive_and_never_declares_winner(self):
        prepared = self.prepare()
        result = evaluate_candidate_comparison(
            prepared=prepared, sealed_submissions=self.submissions(prepared)
        )
        summary = result["descriptive_summary"]
        self.assertEqual(summary["pair_count"], 2)
        self.assertFalse(summary["reference_truth_available"])
        self.assertFalse(summary["candidate_winner_declared"])
        self.assertFalse(summary["accuracy_or_correctness_claim_permitted"])
        self.assertEqual(summary["within_reviewer_candidate_decision_match_rate"]["reviewer-a"], 1.0)

    def test_ambiguous_and_unknown_are_preserved_in_candidate_pair_results(self):
        prepared = self.prepare()
        decisions = {}
        for reviewer in ("reviewer-a", "reviewer-b"):
            decisions[reviewer] = {
                prepared["candidate_manifest"]["pairs"][0]["candidate_a_item_id"]: "AMBIGUOUS",
                prepared["candidate_manifest"]["pairs"][0]["candidate_b_item_id"]: "UNKNOWN",
            }
        result = evaluate_candidate_comparison(
            prepared=prepared,
            sealed_submissions=self.submissions(prepared, decisions),
        )
        pair = result["paired_results"][0]
        self.assertEqual(pair["candidate_a"]["reviewer_decisions"]["reviewer-a"], "AMBIGUOUS")
        self.assertEqual(pair["candidate_b"]["reviewer_decisions"]["reviewer-a"], "UNKNOWN")
        self.assertEqual(result["panel_evaluation"]["adjudicated_reference_count"], 0)

    def test_disagreement_requires_third_reviewer_before_complete_panel(self):
        prepared = self.prepare()
        decisions = {"reviewer-b": {
            prepared["evaluator_manifest"]["item_ids"][0]: "UNKNOWN"
        }}
        primary = self.submissions(prepared, decisions)
        packet = prepare_resolution_packet(
            prepared=prepared["panel"], sealed_submissions=primary
        )
        resolution = make_submission(
            packet=packet,
            responses={
                item["item_id"]: {"decision": "AMBIGUOUS", "rationale": "边界存在多种合理解释"}
                for item in packet["items"]
            },
        )
        result = evaluate_candidate_comparison(
            prepared=prepared, sealed_submissions=primary,
            resolution_submission=resolution,
        )
        self.assertFalse(any(
            row["panel_status"] == "DISAGREEMENT_REQUIRES_THIRD_REVIEW"
            for row in result["panel_evaluation"]["items"].values()
        ))

    def test_private_map_is_sealed_in_durable_panel_ledger(self):
        prepared = self.prepare()
        with tempfile.TemporaryDirectory() as td:
            ledger = DurableReferencePanelLedger(td + "/panel.json")
            sealed = record_candidate_comparison_prepared(ledger=ledger, prepared=prepared)
            events = [row["event"] for row in ledger.snapshot()["events"]]
            private = [row for row in events if row.get("type") == "CANDIDATE_COMPARISON_PRIVATE_MAP"]
            self.assertEqual(len(private), 1)
            self.assertEqual(private[0]["candidate_manifest"]["manifest_sha256"],
                             sealed["candidate_manifest_sha256"])
            self.assertEqual(private[0]["panel_manifest_sha256"],
                             prepared["evaluator_manifest"]["manifest_sha256"])

    def test_tampered_private_manifest_is_rejected(self):
        prepared = self.prepare()
        prepared["candidate_manifest"]["pairs"][0]["candidate_a_item_id"] = "forged"
        with self.assertRaisesRegex(CandidateComparisonError, "digest mismatch"):
            evaluate_candidate_comparison(prepared=prepared, sealed_submissions=self.submissions(prepared))


    def test_rehashed_private_map_cannot_relabel_candidate_items(self):
        prepared = self.prepare()
        pairs = prepared["candidate_manifest"]["pairs"]
        pairs[0]["candidate_a_item_id"], pairs[0]["candidate_b_item_id"] = (
            pairs[0]["candidate_b_item_id"], pairs[0]["candidate_a_item_id"]
        )
        core = {
            key: value for key, value in prepared["candidate_manifest"].items()
            if key != "manifest_sha256"
        }
        import hashlib
        import json
        prepared["candidate_manifest"]["manifest_sha256"] = hashlib.sha256(
            json.dumps(core, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        with self.assertRaisesRegex(CandidateComparisonError, "does not match blinded item contents"):
            evaluate_candidate_comparison(
                prepared=prepared, sealed_submissions=self.submissions(prepared)
            )


if __name__ == "__main__":
    unittest.main()
