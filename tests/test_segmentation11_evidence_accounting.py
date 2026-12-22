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

    def test_lineage_cycle_rejected(self):
        rows = [row("a", "motif", "E1", "S1", parent="E2"), row("b", "motif", "E2", "S2", parent="E1")]
        with self.assertRaises(ValueError):
            account_independent_evidence(rows)

    def test_conflicting_parents_for_same_event_rejected(self):
        rows = [row("a", "motif", "E1", "S1"), row("b", "motif", "E1", "S1", parent="E0")]
        with self.assertRaises(ValueError):
            account_independent_evidence(rows)

    def test_duplicate_occurrence_id_rejected(self):
        with self.assertRaises(ValueError):
            account_independent_evidence([row("a", "motif", "E1", "S1"), row("a", "motif", "E2", "S2")])


if __name__ == "__main__":
    unittest.main()
