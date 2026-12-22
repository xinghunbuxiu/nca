import unittest

from experiments.segmentation11_evidence_accounting import account_independent_evidence


def row(occurrence, event, source, parents=None):
    value = {"occurrence_id": occurrence, "candidate_id": "candidate-A",
             "observation_id": occurrence, "event_id": event, "source_node_id": source}
    if parents is not None:
        value["derived_from_event_ids"] = parents
    return value


class LineageEdgeAdjudicationTests(unittest.TestCase):
    def test_multi_parent_merge_unions_roots_without_promoting_descendant_sources(self):
        result = account_independent_evidence([
            row("o1", "root-A", "source-A"), row("o2", "root-B", "source-B"),
            row("o3", "merge-C", "source-C", ["root-A", "root-B"])])
        support = result["candidate_support"]["candidate-A"]
        self.assertEqual(support["independent_root_event_ids"], ["root-A", "root-B"])
        self.assertEqual(support["independent_source_node_ids"], ["source-A", "source-B"])
        self.assertEqual(support["observed_source_node_ids"], ["source-A", "source-B", "source-C"])
        self.assertEqual(support["derived_event_source_node_ids"], ["source-C"])

    def test_cross_source_relay_chain_keeps_root_and_all_observed_sources(self):
        result = account_independent_evidence([
            row("o1", "root-A", "source-A"), row("o2", "relay-B", "source-B", ["root-A"]),
            row("o3", "relay-C", "source-C", ["relay-B"])])
        support = result["candidate_support"]["candidate-A"]
        self.assertEqual(support["independent_root_event_ids"], ["root-A"])
        self.assertEqual(support["independent_source_node_ids"], ["source-A"])
        self.assertEqual(support["observed_source_node_ids"], ["source-A", "source-B", "source-C"])
        self.assertEqual(support["derived_event_source_node_ids"], ["source-B", "source-C"])

    def test_cycle_members_and_descendants_remain_unresolved(self):
        result = account_independent_evidence([
            row("o1", "event-A", "source-A", ["event-B"]),
            row("o2", "event-B", "source-B", ["event-A"]),
            row("o3", "event-C", "source-C", ["event-A"])])
        self.assertEqual(result["totals"]["independent_root_event_count"], 0)
        self.assertEqual(result["totals"]["cyclic_event_count"], 2)
        self.assertEqual(result["event_lineage"]["event-A"]["status"], "CYCLIC_LINEAGE")
        self.assertEqual(result["event_lineage"]["event-B"]["status"], "CYCLIC_LINEAGE")
        self.assertEqual(result["event_lineage"]["event-C"]["status"], "PARTIALLY_UNRESOLVED_LINEAGE")
        self.assertEqual(result["candidate_support"]["candidate-A"]["independent_root_event_ids"], [])

    def test_conflicting_parent_declarations_are_explicitly_unresolved(self):
        result = account_independent_evidence([
            row("o1", "root-A", "source-A"), row("o2", "root-B", "source-B"),
            row("o3", "derived-C", "source-C", ["root-A"]),
            row("o4", "derived-C", "source-C", ["root-B"])])
        self.assertEqual(result["event_lineage"]["derived-C"]["status"], "CONFLICTING_PARENT_DECLARATIONS")
        self.assertEqual(result["event_lineage"]["derived-C"]["root_event_ids"], [])
        self.assertEqual(result["totals"]["independent_root_event_count"], 2)
        self.assertEqual(result["totals"]["conflicting_parent_declaration_event_count"], 1)


if __name__ == "__main__":
    unittest.main()
