import unittest

from experiments.segmentation11_evidence_accounting import account_independent_evidence


def row(oid, candidate, event, source, parent=None, observation=None):
    result = {
        "occurrence_id": oid, "candidate_id": candidate,
        "observation_id": observation or f"obs-{event}",
        "event_id": event, "source_node_id": source,
    }
    if parent is not None:
        result["derived_from_event_id"] = parent
    return result


class EvidenceAccountingTests(unittest.TestCase):
    def test_duplicate_occurrences_preserved_but_event_count_not_inflated(self):
        rows = [row("a", "motif", "E1", "S1"), row("a-copy", "motif", "E1", "S1")]
        result = account_independent_evidence(rows)
        support = result["candidate_support"]["motif"]
        self.assertEqual(result["totals"]["occurrence_count"], 2)
        self.assertEqual(result["totals"]["unique_event_count"], 1)
        self.assertEqual(support["independent_root_event_count"], 1)
        self.assertEqual(len(result["event_lineage"]["E1"]["occurrence_ids"]), 2)

    def test_derived_chain_counts_one_root_event(self):
        rows = [
            row("root", "motif", "E1", "S1"),
            row("derived", "motif", "E2", "S1", parent="E1"),
            row("derived-again", "motif", "E3", "S2", parent="E2"),
        ]
        result = account_independent_evidence(rows)
        support = result["candidate_support"]["motif"]
        self.assertEqual(support["unique_event_count"], 3)
        self.assertEqual(support["independent_root_event_ids"], ["E1"])
        self.assertEqual(support["independent_root_event_count"], 1)

    def test_multi_parent_event_retains_both_root_lineages(self):
        rows = [
            row("root-a", "motif", "E1", "S1"),
            row("root-b", "motif", "E2", "S2"),
            {"occurrence_id":"joined", "candidate_id":"motif", "observation_id":"obs-E3",
             "event_id":"E3", "source_node_id":"S3", "derived_from_event_ids":["E1","E2"]},
        ]
        result = account_independent_evidence(rows)
        lineage = result["event_lineage"]["E3"]
        support = result["candidate_support"]["motif"]
        self.assertEqual(lineage["root_event_ids"], ["E1", "E2"])
        self.assertEqual(support["independent_root_event_count"], 2)
        self.assertEqual(support["independent_source_node_ids"], ["S1", "S2"])

    def test_multi_parent_diamond_does_not_double_count_shared_root(self):
        rows = [
            row("root", "motif", "E1", "S1"),
            row("branch", "motif", "E2", "S2", parent="E1"),
            {"occurrence_id":"join", "candidate_id":"motif", "observation_id":"obs-E3",
             "event_id":"E3", "source_node_id":"S3", "derived_from_event_ids":["E1","E2"]},
        ]
        result = account_independent_evidence(rows)
        self.assertEqual(result["event_lineage"]["E3"]["root_event_ids"], ["E1"])
        self.assertEqual(result["candidate_support"]["motif"]["independent_root_event_count"], 1)

    def test_partial_missing_multi_parent_keeps_known_root_and_flags_unresolved(self):
        rows = [
            row("root", "motif", "E1", "S1"),
            {"occurrence_id":"partial", "candidate_id":"motif", "observation_id":"obs-E2",
             "event_id":"E2", "source_node_id":"S2", "derived_from_event_ids":["E1","MISSING"]},
        ]
        result = account_independent_evidence(rows)
        self.assertEqual(result["event_lineage"]["E2"]["root_event_ids"], ["E1"])
        self.assertEqual(result["event_lineage"]["E2"]["status"], "PARTIALLY_UNRESOLVED_LINEAGE")
        self.assertEqual(result["candidate_support"]["motif"]["independent_root_event_count"], 1)
        self.assertEqual(result["candidate_support"]["motif"]["unresolved_event_ids"], ["E2"])

    def test_parent_list_must_be_unique_and_not_mixed_with_single_parent(self):
        row_data = row("x", "motif", "E1", "S1", parent="E0")
        row_data["derived_from_event_ids"] = ["E0"]
        with self.assertRaises(ValueError):
            account_independent_evidence([row_data])
        duplicate = row("y", "motif", "E2", "S2")
        duplicate["derived_from_event_ids"] = ["E1", "E1"]
        with self.assertRaises(ValueError):
            account_independent_evidence([duplicate])

    def test_distinct_root_events_and_sources_remain_independent(self):
        rows = [row("a", "motif", "E1", "S1"), row("b", "motif", "E2", "S2")]
        result = account_independent_evidence(rows)
        support = result["candidate_support"]["motif"]
        self.assertEqual(support["independent_root_event_count"], 2)
        self.assertEqual(support["independent_source_node_ids"], ["S1", "S2"])

    def test_missing_parent_is_unresolved_not_independent(self):
        result = account_independent_evidence([row("a", "motif", "E2", "S2", parent="MISSING")])
        support = result["candidate_support"]["motif"]
        self.assertEqual(support["independent_root_event_count"], 0)
        self.assertEqual(support["unresolved_event_ids"], ["E2"])

    def test_conflicting_source_nodes_do_not_inflate_independent_source_count(self):
        rows = [
            row("a", "motif", "E1", "S1"),
            row("copy", "motif", "E1", "S-copy"),
        ]
        support = account_independent_evidence(rows)["candidate_support"]["motif"]
        self.assertEqual(support["independent_source_node_count"], 0)
        self.assertEqual(support["independent_source_identity_ambiguous_root_event_ids"], ["E1"])

    def test_lineage_cycle_is_explicitly_unresolved_not_promoted_to_roots(self):
        rows = [row("a", "motif", "E1", "S1", parent="E2"), row("b", "motif", "E2", "S2", parent="E1")]
        result = account_independent_evidence(rows)
        self.assertEqual(result["totals"]["independent_root_event_count"], 0)
        self.assertEqual(result["totals"]["cyclic_event_count"], 2)
        self.assertEqual(result["event_lineage"]["E1"]["status"], "CYCLIC_LINEAGE")
        self.assertEqual(result["event_lineage"]["E2"]["status"], "CYCLIC_LINEAGE")

    def test_conflicting_parents_for_same_event_are_explicitly_unresolved(self):
        rows = [row("a", "motif", "E1", "S1"), row("b", "motif", "E1", "S1", parent="E0")]
        result = account_independent_evidence(rows)
        self.assertEqual(result["event_lineage"]["E1"]["status"], "CONFLICTING_PARENT_DECLARATIONS")
        self.assertEqual(result["event_lineage"]["E1"]["root_event_ids"], [])
        self.assertEqual(result["totals"]["conflicting_parent_declaration_event_count"], 1)

    def test_duplicate_occurrence_id_rejected(self):
        with self.assertRaises(ValueError):
            account_independent_evidence([row("a", "motif", "E1", "S1"), row("a", "motif", "E2", "S2")])

    def test_missing_source_identity_is_unresolved_not_synthesized(self):
        rows = [
            {"occurrence_id":"a", "candidate_id":"motif", "observation_id":"obs-E1",
             "event_id":"E1"},
        ]
        result = account_independent_evidence(rows)
        lineage = result["event_lineage"]["E1"]
        support = result["candidate_support"]["motif"]
        self.assertEqual(lineage["source_node_ids"], [])
        self.assertEqual(lineage["source_identity_status"], "UNRESOLVED_MISSING_SOURCE")
        self.assertEqual(support["independent_root_event_count"], 1)
        self.assertEqual(support["independent_source_node_count"], 0)
        self.assertEqual(support["independent_source_identity_unresolved_root_event_ids"], ["E1"])

    def test_partially_missing_source_identity_is_not_called_unambiguous(self):
        rows = [
            row("known", "motif", "E1", "S1"),
            {"occurrence_id":"unknown", "candidate_id":"motif", "observation_id":"obs-E1",
             "event_id":"E1"},
        ]
        result = account_independent_evidence(rows)
        lineage = result["event_lineage"]["E1"]
        self.assertEqual(lineage["source_node_ids"], ["S1"])
        self.assertEqual(lineage["source_identity_status"], "PARTIALLY_UNRESOLVED_SOURCE")
        self.assertEqual(result["candidate_support"]["motif"]["independent_source_node_count"], 0)

    def test_independent_events_from_same_source_are_two_roots_but_one_source(self):
        rows = [row("a", "motif", "E1", "S1"), row("b", "motif", "E2", "S1")]
        support = account_independent_evidence(rows)["candidate_support"]["motif"]
        self.assertEqual(support["independent_root_event_count"], 2)
        self.assertEqual(support["independent_source_node_ids"], ["S1"])
        self.assertEqual(support["independent_source_node_count"], 1)
        self.assertEqual(support["observed_source_node_ids"], ["S1"])

    def test_derived_event_new_source_is_observed_not_independent_root_source(self):
        rows = [
            row("root", "motif", "E1", "S1"),
            row("derived", "motif", "E2", "S2", parent="E1"),
        ]
        support = account_independent_evidence(rows)["candidate_support"]["motif"]
        self.assertEqual(support["independent_root_event_count"], 1)
        self.assertEqual(support["independent_source_node_ids"], ["S1"])
        self.assertEqual(support["observed_source_node_ids"], ["S1", "S2"])
        self.assertEqual(support["derived_event_source_node_ids"], ["S2"])
        self.assertEqual(support["derived_event_source_node_count"], 1)


if __name__ == "__main__":
    unittest.main()
