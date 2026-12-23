import unittest
import hashlib
import json

from experiments.segmentation11_raw_candidate_proposal import propose_raw_candidates
from experiments.segmentation11_candidate_path_lattice import build_candidate_path_lattice
from experiments.segmentation11_raw_proposal_adjudication_bridge import (
    BridgeError, materialize_proposals,
)

TRAINING = {
    "train-01": "甲乙丙甲乙丙",
    "train-02": "甲乙丙甲乙",
    "train-03": "甲乙丙",
}
TARGETS = {
    "target-01": "壬甲乙丙甲乙丙癸",
    "target-02": "辛甲乙壬",
    "target-03": "完全未见",
}
CONTEXTS = {"train-01": "ctx-A", "train-02": "ctx-B", "train-03": "ctx-C"}


class RawProposalAdjudicationBridgeTests(unittest.TestCase):
    def proposal(self):
        return propose_raw_candidates(
            TRAINING, TARGETS, method="FREQUENCY_OVERLAP",
            min_length=1, max_length=3, min_occurrences=3,
            min_distinct_observations=2, training_contexts=CONTEXTS,
            code_revision="BRIDGE-FIXTURE-01",
        )

    def test_proposals_materialize_only_as_proposed_links(self):
        result = materialize_proposals(
            proposal_result=self.proposal(), training=TRAINING, targets=TARGETS,
            training_contexts=CONTEXTS,
            source_node_ids={"target-01": "source-A"},
            event_ids={"target-01": "event-A"},
        )
        self.assertTrue(result["support_links"])
        self.assertTrue(all(x["lifecycle_state"] == "PROPOSED" for x in result["support_links"]))
        self.assertEqual(result["active_accepted_support"], {})
        self.assertTrue(result["invariants"]["no_proposal_is_implicitly_accepted"])
        self.assertEqual(result["abstentions"], [
            {"observation_id": "target-03", "reason": "NO_ELIGIBLE_MATCH"}
        ])

    def test_equal_surface_ids_are_surface_family_keys_not_semantic_identity(self):
        proposal = self.proposal()
        result = materialize_proposals(
            proposal_result=proposal, training=TRAINING, targets=TARGETS,
            training_contexts=CONTEXTS,
        )
        by_surface = {}
        for row in result["occurrences"]:
            by_surface.setdefault(row["surface"], set()).add(row["candidate_id"])
        for surface, candidate_ids in by_surface.items():
            self.assertEqual(len(candidate_ids), 1, surface)
        self.assertEqual(len({x["occurrence_id"] for x in result["occurrences"]}),
                         len(result["occurrences"]))
        # Equal surface IDs are only a deterministic grouping key. This fixture
        # supplies no adjudicated semantic hypothesis identity.
        self.assertTrue(all("hypothesis_id" not in x for x in result["occurrences"]))

    def test_overlapping_target_spans_remain_distinct_occurrences(self):
        result = materialize_proposals(
            proposal_result=self.proposal(), training=TRAINING, targets=TARGETS,
            training_contexts=CONTEXTS,
        )
        spans = [x for x in result["occurrences"] if x["observation_id"] == "target-01"]
        pairs = {(x["start"], x["end"], x["surface"]) for x in spans}
        self.assertTrue(any(a[0] < b[0] < a[1] for a in pairs for b in pairs))
        self.assertEqual(len(spans), len({x["occurrence_id"] for x in spans}))

    def test_training_provenance_is_not_materialized_as_active_support(self):
        result = materialize_proposals(
            proposal_result=self.proposal(), training=TRAINING, targets=TARGETS,
            training_contexts=CONTEXTS,
        )
        self.assertTrue(result["proposal_training_evidence"])
        self.assertTrue(all(x["role"].endswith("NOT_ACCEPTED_SUPPORT")
                            for x in result["proposal_training_evidence"]))
        linked_occurrences = {x["occurrence_id"] for x in result["support_links"]}
        self.assertEqual(linked_occurrences, {x["occurrence_id"] for x in result["occurrences"]})

    def test_input_or_source_tampering_fails_closed(self):
        with self.assertRaisesRegex(BridgeError, "input digest"):
            materialize_proposals(
                proposal_result=self.proposal(), training={**TRAINING, "train-01": "被篡改"},
                targets=TARGETS, training_contexts=CONTEXTS,
            )
        tampered = self.proposal()
        tampered["targets"][0]["source_text_digest"] = "0" * 64
        core_keys = ("schema", "method", "code_revision", "config", "input_digest",
                     "training_observation_count", "target_observation_count", "targets")
        core = {key: tampered[key] for key in core_keys}
        tampered["output_digest"] = hashlib.sha256(json.dumps(
            core, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")).hexdigest()
        with self.assertRaisesRegex(BridgeError, "target source digest"):
            materialize_proposals(
                proposal_result=tampered, training=TRAINING, targets=TARGETS,
                training_contexts=CONTEXTS,
            )


    def test_proposal_output_digest_tampering_fails_closed(self):
        tampered = self.proposal()
        tampered["targets"][0]["spans"][0]["surface"] = "伪造"
        with self.assertRaisesRegex(BridgeError, "output digest"):
            materialize_proposals(
                proposal_result=tampered, training=TRAINING, targets=TARGETS,
                training_contexts=CONTEXTS,
            )


    def test_only_explicit_lifecycle_event_activates_a_proposal(self):
        proposal = self.proposal()
        base = materialize_proposals(
            proposal_result=proposal, training=TRAINING, targets=TARGETS,
            training_contexts=CONTEXTS,
        )
        link = base["support_links"][0]
        event = {
            "lifecycle_event_id": "review-event-001",
            "decision_id": "review-decision-001",
            "link_id": link["link_id"],
            "from_state": "PROPOSED",
            "to_state": "ACCEPTED",
            "expected_revision": 0,
            "reviewer_id": "reviewer-controlled-fixture",
            "occurred_at": "2026-12-23T10:30:00Z",
            "rationale": "Explicit controlled fixture adjudication",
            "evidence_refs": [proposal["output_digest"]],
        }
        adjudicated = materialize_proposals(
            proposal_result=proposal, training=TRAINING, targets=TARGETS,
            training_contexts=CONTEXTS, lifecycle_events=[event],
        )
        self.assertEqual(adjudicated["support_links"][0]["lifecycle_state"], "ACCEPTED")
        self.assertTrue(adjudicated["active_accepted_support"])
        self.assertEqual(sum(len(v) for v in adjudicated["active_accepted_support"].values()), 1)
        self.assertTrue(adjudicated["invariants"]["active_support_requires_explicit_lifecycle_event"])
        self.assertTrue(adjudicated["invariants"]["links_have_proposed_initial_state"])

    def test_unresolved_or_absent_adjudication_keeps_all_links_proposed(self):
        result = materialize_proposals(
            proposal_result=self.proposal(), training=TRAINING, targets=TARGETS,
            training_contexts=CONTEXTS, lifecycle_events=[],
        )
        self.assertTrue(all(x["lifecycle_state"] == "PROPOSED" for x in result["support_links"]))
        self.assertEqual(result["active_accepted_support"], {})

    def test_target_context_and_timestamp_are_preserved_on_occurrences(self):
        result = materialize_proposals(
            proposal_result=self.proposal(), training=TRAINING, targets=TARGETS,
            training_contexts=CONTEXTS,
            target_contexts={"target-01": "customer-support"},
            target_timestamps={"target-01": "2026-12-23T10:30:00+08:00"},
        )
        rows = [x for x in result["occurrences"] if x["observation_id"] == "target-01"]
        self.assertTrue(rows)
        self.assertTrue(all(x["context"] == "customer-support" for x in rows))
        self.assertTrue(all(x["timestamp"] == "2026-12-23T10:30:00+08:00" for x in rows))

    def test_target_provenance_survives_into_candidate_path_lattice(self):
        result = materialize_proposals(
            proposal_result=self.proposal(), training=TRAINING, targets=TARGETS,
            training_contexts=CONTEXTS,
            source_node_ids={"target-01": "source-node-1"},
            event_ids={"target-01": "event-1"},
            target_contexts={"target-01": "customer-support"},
            target_timestamps={"target-01": "2026-12-23T10:30:00+08:00"},
        )
        lattice = build_candidate_path_lattice(
            result["occurrences"], result["support_links"],
            {"target-01": TARGETS["target-01"],
             "target-02": TARGETS["target-02"]},
        )
        arcs = [arc for group in lattice["lattices"]
                for arc in group["candidate_arcs"]
                if arc["occurrence_id"] in {
                    row["occurrence_id"] for row in result["occurrences"]
                    if row["observation_id"] == "target-01"}]
        self.assertTrue(arcs)
        self.assertTrue(all(arc["timestamp"] == "2026-12-23T10:30:00+08:00" for arc in arcs))
        self.assertTrue(all(arc["context"] == "customer-support" for arc in arcs))
        self.assertTrue(all(arc["event_id"] == "event-1" for arc in arcs))
        self.assertTrue(all(arc["source_node_id"] == "source-node-1" for arc in arcs))

    def test_naive_target_timestamp_is_rejected(self):
        with self.assertRaisesRegex(BridgeError, "timezone-aware ISO-8601"):
            materialize_proposals(
                proposal_result=self.proposal(), training=TRAINING, targets=TARGETS,
                training_contexts=CONTEXTS,
                target_timestamps={"target-01": "2026-12-23T10:30:00"},
            )

    def test_optional_metadata_rejects_non_mapping_values(self):
        for field in ("source_node_ids", "event_ids", "training_contexts",
                      "target_contexts", "target_timestamps"):
            with self.subTest(field=field):
                with self.assertRaisesRegex(BridgeError, f"{field} must be a mapping"):
                    materialize_proposals(
                        proposal_result=self.proposal(), training=TRAINING, targets=TARGETS,
                        **{field: []},
                    )

    def test_context_metadata_must_match_digest(self):
        with self.assertRaisesRegex(BridgeError, "input digest"):
            materialize_proposals(
                proposal_result=self.proposal(), training=TRAINING, targets=TARGETS,
                training_contexts={"train-01": "forged-context"},
            )


if __name__ == "__main__":
    unittest.main()
