import unittest

from experiments.evaluate_observable_provenance_identifiability import (
    build_observable_packet,
    build_result,
    decide_from_observables,
    evaluate_declared_and_adversarial_controls,
    evaluate_indistinguishable_worlds,
)


class ObservableProvenanceIdentifiabilityTests(unittest.TestCase):
    def test_indistinguishable_hidden_worlds_have_identical_observable_bytes(self):
        rows = evaluate_indistinguishable_worlds()
        self.assertEqual(len({row["observable_sha256"] for row in rows}), 1)
        self.assertEqual(len({row["observable_byte_count"] for row in rows}), 1)

    def test_indistinguishable_hidden_worlds_have_identical_decisions(self):
        rows = evaluate_indistinguishable_worlds()
        decisions = [row["decision"] for row in rows]
        self.assertTrue(all(item == decisions[0] for item in decisions))

    def test_valid_signatures_and_witnesses_still_abstain_on_independence(self):
        rows = evaluate_indistinguishable_worlds()
        for row in rows:
            decision = row["decision"]
            self.assertEqual(decision["lineage_status"], "VALID_DECLARATIONS")
            self.assertEqual(decision["witness_status"], "WITNESSED_COLLECTION_EVENTS")
            self.assertEqual(decision["decision"], "UNKNOWN_INDEPENDENCE")
            self.assertFalse(decision["independence_proven"])
            self.assertFalse(decision["observations_proven"])
            self.assertFalse(decision["claim_truth_proven"])

    def test_decision_function_accepts_no_hidden_truth_arguments(self):
        packet, registry = build_observable_packet()
        result = decide_from_observables(packet, registry)
        self.assertEqual(result["decision"], "UNKNOWN_INDEPENDENCE")

    def test_declared_copy_chain_is_visible_and_deduplicated(self):
        controls = evaluate_declared_and_adversarial_controls()
        copy = controls["declared_copy_chain"]
        self.assertEqual(copy["publisher_count"], 3)
        self.assertEqual(copy["origin_source_count"], 1)
        self.assertEqual(copy["status"], "SINGLE_ORIGIN")
        self.assertFalse(copy["independence_proven"])

    def test_unknown_ancestry_remains_incomplete(self):
        controls = evaluate_declared_and_adversarial_controls()
        self.assertEqual(
            controls["unknown_ancestry"]["status"], "INCOMPLETE_LINEAGE"
        )
        self.assertEqual(controls["unknown_ancestry"]["unknown_lineage_count"], 1)

    def test_missing_witness_pair_is_rejected(self):
        controls = evaluate_declared_and_adversarial_controls()
        self.assertEqual(
            controls["missing_witness_pair_status"], "INCOMPLETE_WITNESS_PAIR"
        )

    def test_replayed_collection_batch_is_rejected(self):
        controls = evaluate_declared_and_adversarial_controls()
        self.assertEqual(
            controls["replayed_collection_batch_status"], "REPLAY_DETECTED"
        )

    def test_tampered_signature_and_unknown_key_are_rejected(self):
        controls = evaluate_declared_and_adversarial_controls()
        self.assertEqual(
            controls["tampered_lineage_signature_status"], "UNTRUSTED_ATTESTATION"
        )
        self.assertEqual(
            controls["unknown_signing_key_status"], "UNTRUSTED_ATTESTATION"
        )

    def test_all_evaluator_assertions_pass(self):
        self.assertTrue(build_result()["passed"])


if __name__ == "__main__":
    unittest.main()
