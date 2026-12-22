import unittest
from experiments.segmentation11_candidate_lineage_overlap import audit_candidate_lineage_overlap


def row(oid, candidate, event, source, parent=None):
    value = {
        "occurrence_id": oid, "candidate_id": candidate,
        "observation_id": f"obs-{oid}", "event_id": event,
        "source_node_id": source, "timestamp": f"2026-12-{len(oid):02d}T00:00:00Z",
        "context": "controlled-fixture",
    }
    if parent:
        value["derived_from_event_id"] = parent
    return value


class CandidateLineageOverlapTests(unittest.TestCase):
    def test_same_root_supporting_multiple_candidates_is_one_global_root(self):
        rows = [
            row("a1", "candidate-A", "root-1", "source-1"),
            row("b1", "candidate-B", "root-1", "source-1"),
        ]
        result = audit_candidate_lineage_overlap(rows)
        self.assertEqual(result["totals"]["global_unique_root_event_count"], 1)
        self.assertEqual(result["totals"]["root_events_shared_across_candidates"], 1)
        self.assertEqual(result["candidate_support"]["candidate-A"]["independent_root_event_count"], 1)
        self.assertEqual(result["candidate_support"]["candidate-B"]["independent_root_event_count"], 1)
        self.assertEqual(result["shared_root_events"][0]["candidate_ids"], ["candidate-A", "candidate-B"])

    def test_derived_event_keeps_root_identity_across_candidate_branches(self):
        rows = [
            row("root", "candidate-A", "root-1", "source-1"),
            row("branch-a", "candidate-A", "derived-a", "source-a", "root-1"),
            row("branch-b", "candidate-B", "derived-b", "source-b", "root-1"),
        ]
        result = audit_candidate_lineage_overlap(rows)
        self.assertEqual(result["candidate_support"]["candidate-A"]["independent_root_event_ids"], ["root-1"])
        self.assertEqual(result["candidate_support"]["candidate-B"]["independent_root_event_ids"], ["root-1"])
        self.assertEqual(result["totals"]["global_unique_root_event_count"], 1)
        self.assertEqual(result["totals"]["root_events_shared_across_candidates"], 1)

    def test_independent_roots_are_not_collapsed_when_candidates_overlap(self):
        rows = [
            row("a", "candidate-A", "root-1", "source-1"),
            row("b", "candidate-B", "root-2", "source-2"),
            row("c", "candidate-B", "root-1", "source-1"),
        ]
        result = audit_candidate_lineage_overlap(rows)
        self.assertEqual(result["totals"]["global_unique_root_event_count"], 2)
        self.assertEqual(result["candidate_support"]["candidate-B"]["independent_root_event_ids"], ["root-1", "root-2"])

    def test_unresolved_branch_does_not_create_root_or_hide_known_root(self):
        rows = [
            row("root", "candidate-A", "root-1", "source-1"),
            {"occurrence_id": "partial", "candidate_id": "candidate-B",
             "observation_id": "obs-partial", "event_id": "partial-event",
             "source_node_id": "source-b", "derived_from_event_ids": ["root-1", "missing-root"]},
        ]
        result = audit_candidate_lineage_overlap(rows)
        self.assertEqual(result["candidate_support"]["candidate-B"]["independent_root_event_ids"], ["root-1"])
        self.assertEqual(result["candidate_support"]["candidate-B"]["unresolved_event_ids"], ["partial-event"])
        self.assertEqual(result["totals"]["global_unique_root_event_count"], 1)
        self.assertTrue(result["invariants"]["unresolved_events_excluded_from_root_membership"])

    def test_candidate_membership_is_not_global_evidence_sum(self):
        rows = [
            row("a", "candidate-A", "root-1", "source-1"),
            row("b", "candidate-B", "root-1", "source-1"),
            row("c", "candidate-C", "root-1", "source-1"),
        ]
        result = audit_candidate_lineage_overlap(rows)
        local_sum = sum(x["independent_root_event_count"] for x in result["candidate_support"].values())
        self.assertEqual(local_sum, 3)
        self.assertEqual(result["totals"]["global_unique_root_event_count"], 1)
        self.assertTrue(result["invariants"]["candidate_memberships_not_summed_as_global_evidence"])

    def test_occurrences_and_candidate_membership_provenance_are_order_invariant(self):
        rows = [row("a", "candidate-A", "root-1", "source-1"),
                row("b", "candidate-B", "root-1", "source-1"),
                row("c", "candidate-B", "root-2", "source-2")]
        self.assertEqual(audit_candidate_lineage_overlap(rows),
                         audit_candidate_lineage_overlap(list(reversed(rows))))


if __name__ == "__main__":
    unittest.main()
