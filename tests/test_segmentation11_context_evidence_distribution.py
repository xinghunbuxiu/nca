import unittest

from experiments.segmentation11_context_evidence_distribution import audit_context_evidence_distribution


def row(oid, candidate, event, source, context, parent=None):
    value = {"occurrence_id": oid, "candidate_id": candidate, "observation_id": "obs-" + oid,
             "event_id": event, "source_node_id": source, "context": context}
    if parent:
        value["derived_from_event_id"] = parent
    return value


class ContextEvidenceDistributionTests(unittest.TestCase):
    def test_same_root_in_multiple_contexts_counts_once_globally(self):
        result = audit_context_evidence_distribution([
            row("a", "motif", "E1", "S1", "chat"),
            row("b", "motif", "E1", "S1", "document"),
        ])
        candidate = result["candidate_summaries"][0]
        self.assertEqual(candidate["independent_root_event_count"], 1)
        self.assertEqual(candidate["root_support_context_presence"], [
            {"root_event_id": "E1", "contexts": ["chat", "document"]}
        ])
        self.assertEqual(result["global_evidence_totals"]["independent_root_event_count"], 1)

    def test_derived_event_in_new_context_inherits_global_root(self):
        result = audit_context_evidence_distribution([
            row("root", "motif", "E1", "S1", "chat"),
            row("derived", "motif", "E2", "S2", "document", "E1"),
        ])
        views = {item["context"]: item for item in result["candidate_context_views"]}
        self.assertEqual(views["document"]["supporting_root_event_ids"], ["E1"])
        self.assertEqual(views["document"]["unresolved_event_ids"], [])
        self.assertEqual(views["document"]["direct_root_event_count"], 0)
        self.assertEqual(result["candidate_summaries"][0]["independent_root_event_count"], 1)

    def test_independent_events_same_source_are_two_roots_but_one_source(self):
        result = audit_context_evidence_distribution([
            row("a", "motif", "E1", "S1", "chat"),
            row("b", "motif", "E2", "S1", "meeting"),
        ])
        candidate = result["candidate_summaries"][0]
        self.assertEqual(candidate["independent_root_event_count"], 2)
        views = result["candidate_context_views"]
        self.assertEqual(sum(x["independent_source_node_count"] for x in views), 2)

    def test_conflicting_source_identity_is_ambiguous_not_diverse(self):
        result = audit_context_evidence_distribution([
            row("a", "motif", "E1", "S1", "chat"),
            row("b", "motif", "E1", "S2", "document"),
        ])
        views = result["candidate_context_views"]
        self.assertEqual(sum(x["independent_source_node_count"] for x in views), 0)
        self.assertTrue(all(x["ambiguous_root_source_event_ids"] == ["E1"] for x in views))

    def test_missing_parent_remains_unresolved_without_inventing_root(self):
        result = audit_context_evidence_distribution([
            row("a", "motif", "E2", "S2", "document", "MISSING")
        ])
        view = result["candidate_context_views"][0]
        self.assertEqual(view["supporting_root_event_count"], 0)
        self.assertEqual(view["unresolved_event_ids"], ["E2"])

    def test_all_occurrences_are_preserved(self):
        rows = [row("a", "motif", "E1", "S1", "chat"),
                row("b", "motif", "E1", "S1", "chat")]
        result = audit_context_evidence_distribution(rows)
        self.assertEqual(len(result["occurrences"]), 2)
        self.assertTrue(result["invariants"]["all_occurrences_preserved"])

    def test_empty_input(self):
        result = audit_context_evidence_distribution([])
        self.assertEqual(result["candidate_context_views"], [])
        self.assertEqual(result["global_independent_root_event_ids"], [])


if __name__ == "__main__":
    unittest.main()
