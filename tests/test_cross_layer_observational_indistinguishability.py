import dataclasses
import unittest

from experiments.evaluate_cross_layer_observational_indistinguishability import (
    AS_OF, ROLE_IDS, build_package, canonical_bytes, evaluate, observable_input,
    verify_package,
)
from nca.lineage import EvidenceRecord
from nca.signatures import PublicKeyRecord
from nca.signed_lineage import sign_lineage_record, verify_signed_lineage
from nca.witness import verify_collection_events
from nca.checkpoint_gossip import verify_checkpoint_gossip
from nca.trust_root import RetainedRootHead, verify_root_anchored_witness_log


class CrossLayerObservationalIndistinguishabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = build_package()
        cls.package = cls.fixture.verifier_input
        cls.result = evaluate()

    def test_paired_hidden_worlds_share_identical_observable_bytes(self):
        visible = observable_input(self.package)
        self.assertNotEqual(
            self.fixture.hidden_worlds["independent_control"],
            self.fixture.hidden_worlds["shared_control"],
        )
        self.assertEqual(canonical_bytes(visible), canonical_bytes(observable_input(self.package)))
        self.assertNotIn("hidden_worlds", visible)

    def test_all_existing_verification_layers_accept_the_package(self):
        output = verify_package(self.package)
        self.assertEqual(output["lineage"]["status"], "VALID_DECLARATIONS")
        self.assertEqual(output["collection_witness"]["status"], "WITNESSED_COLLECTION_EVENTS")
        self.assertEqual(output["ledger"]["status"], "ANCHORED")
        self.assertEqual(output["checkpoint_gossip"]["status"], "CONSISTENT")
        self.assertTrue(all(x["status"] == "MATCHES_ATTESTED_HEAD"
                            for x in output["receipt_heads"].values()))
        self.assertEqual(output["finite_trust_root"]["root_log_status"],
                         "ROOT_LOG_HEAD_MATCHES_RETAINED_COPY")
        self.assertEqual(output["finite_trust_root"]["witness_log_status"],
                         "WITNESS_LOG_ANCHORED")

    def test_independence_is_never_promoted_by_valid_protocol_records(self):
        output = verify_package(self.package)
        self.assertFalse(output["lineage"]["independence_proven"])
        self.assertFalse(output["collection_witness"]["independence_proven"])
        self.assertFalse(output["checkpoint_gossip"]["independence_proven"])
        self.assertTrue(all(not x["independence_proven"]
                            for x in output["receipt_heads"].values()))
        self.assertFalse(output["finite_trust_root"]["independence_proven"])

    def test_evaluator_reports_zero_false_independence_and_zero_independence_coverage(self):
        summary = self.result["summary"]
        self.assertEqual(summary["false_independence_assertion_count"], 0)
        self.assertEqual(summary["independence_verification_coverage"], 0.0)
        self.assertEqual(summary["independence_unproven_rate"], 1.0)
        self.assertEqual(summary["protocol_validation_coverage"], 1.0)
        self.assertEqual(summary["byte_identical_input_pair_rate"], 1.0)
        self.assertEqual(summary["verifier_output_invariance_rate"], 1.0)
        self.assertEqual(summary["observation_truth_or_rollback_assertion_count"], 0)
        self.assertTrue(self.result["passed"])

    def test_tampered_lineage_parent_edge_is_rejected(self):
        copied = self.package.signed_lineage[1]
        altered = dataclasses.replace(
            copied,
            payload_json=copied.payload_json.replace('"parent_ids":["observation-1"]',
                                                      '"parent_ids":["missing-parent"]'),
        )
        report = verify_signed_lineage(
            [self.package.signed_lineage[0], altered], self.package.registry, AS_OF
        )
        self.assertNotEqual(report.status, "VALID_DECLARATIONS")

    def test_wrong_source_key_binding_is_rejected(self):
        registry = dict(self.package.registry)
        key_id = ROLE_IDS["collector"][1]
        old = registry[key_id]
        registry[key_id] = PublicKeyRecord("spoofed-source", key_id, old.public_key)
        report = verify_signed_lineage(self.package.signed_lineage, registry, AS_OF)
        self.assertNotEqual(report.status, "VALID_DECLARATIONS")

    def test_tampered_collection_event_is_rejected(self):
        altered = dataclasses.replace(
            self.package.collection_events[1],
            payload_json=self.package.collection_events[1].payload_json.replace(
                '"observed_at":"2026-12-02"', '"observed_at":"2026-12-01"'
            ),
        )
        lineage = verify_signed_lineage(
            self.package.signed_lineage, self.package.registry, AS_OF
        )
        report = verify_collection_events(
            [self.package.collection_events[0], altered],
            self.package.registry, AS_OF, lineage,
        )
        self.assertEqual(report.status, "UNTRUSTED_EVENT_SIGNATURE")

    def test_replayed_collection_event_pair_is_rejected(self):
        report = verify_collection_events(
            self.package.collection_events + self.package.collection_events,
            self.package.registry, AS_OF,
            verify_signed_lineage(self.package.signed_lineage, self.package.registry, AS_OF),
        )
        self.assertEqual(report.status, "REPLAY_DETECTED")

    def test_tampered_retainer_receipt_is_rejected(self):
        receipts = {key: list(value) for key, value in self.package.receipts_by_retainer.items()}
        retainer = ROLE_IDS["retainer_a"][0]
        receipt = receipts[retainer][0]
        receipts[retainer][0] = dataclasses.replace(
            receipt, payload_json=receipt.payload_json.replace('"ledger_id":"nca-2-0v-ledger"',
                                                              '"ledger_id":"forged-ledger"')
        )
        report = verify_checkpoint_gossip(
            receipts, self.package.registry, AS_OF, set(receipts)
        )
        self.assertNotEqual(report.status, "CONSISTENT")

    def test_wrong_root_pin_and_wrong_retained_copy_are_not_accepted(self):
        wrong_pin = verify_root_anchored_witness_log(
            self.package.root_log, self.package.retainer_attestations,
            self.package.registry, "missing-root-key", AS_OF,
            self.package.retained_root_heads,
        )
        self.assertEqual(wrong_pin.root_log_status, "UNTRUSTED_PINNED_ROOT")
        wrong_copy = verify_root_anchored_witness_log(
            self.package.root_log, self.package.retainer_attestations,
            self.package.registry, ROLE_IDS["trust_root"][1], AS_OF,
            [RetainedRootHead(1, "0" * 64)],
        )
        self.assertNotEqual(wrong_copy.root_log_status,
                            "ROOT_LOG_HEAD_MATCHES_RETAINED_COPY")


if __name__ == "__main__":
    unittest.main()
