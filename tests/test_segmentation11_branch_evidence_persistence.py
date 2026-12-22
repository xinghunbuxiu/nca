import unittest
from experiments.segmentation11_branch_evidence_persistence import audit_branch_evidence_persistence


def motif_rows(obs, event, source, timestamp, context="chat", parent=None):
    rows = []
    for oid, cid, surface, start, end in (
        ("a", "A", "云舟海港", 0, 4),
        ("b", "B", "海港山川", 2, 6),
        ("c", "C", "山川湖泊", 4, 8),
    ):
        row = {
            "occurrence_id": f"{obs}-{oid}", "candidate_id": cid,
            "surface": surface, "start": start, "end": end,
            "observation_id": obs, "event_id": event,
            "source_node_id": source, "timestamp": timestamp,
            "context": context,
        }
        if parent:
            row["derived_from_event_id"] = parent
        rows.append(row)
    return rows


class BranchEvidencePersistenceTests(unittest.TestCase):
    def test_repeated_same_root_deduplicates_support(self):
        rows = motif_rows("o1", "root-1", "src-1", "2026-01-01T00:00:00Z")
        rows += motif_rows("o2", "root-1", "src-1", "2026-01-02T00:00:00Z")
        profile = audit_branch_evidence_persistence(rows)["profiles"][0]
        self.assertEqual(profile["motif_instance_count"], 2)
        self.assertEqual(profile["independent_root_event_count"], 1)
        self.assertEqual(profile["interpretation"], "REOBSERVED_WITH_ONE_SHARED_ROOT")

    def test_derived_replay_does_not_add_root(self):
        rows = motif_rows("o1", "root-1", "src-1", "2026-01-01T00:00:00Z")
        rows += motif_rows("o2", "derived-1", "src-copy", "2026-01-02T00:00:00Z",
                           parent="root-1")
        profile = audit_branch_evidence_persistence(rows)["profiles"][0]
        self.assertEqual(profile["independent_root_event_ids"], ["root-1"])
        self.assertEqual(profile["independent_source_node_ids"], ["src-1"])

    def test_independent_root_same_source(self):
        rows = motif_rows("o1", "root-1", "src-1", "2026-01-01T00:00:00Z")
        rows += motif_rows("o2", "root-2", "src-1", "2026-01-02T00:00:00Z")
        profile = audit_branch_evidence_persistence(rows)["profiles"][0]
        self.assertEqual(profile["independent_root_event_count"], 2)
        self.assertEqual(profile["independent_source_node_count"], 1)
        self.assertEqual(profile["interpretation"], "INDEPENDENT_ROOTS_SAME_SOURCE")

    def test_independent_roots_multiple_sources(self):
        rows = motif_rows("o1", "root-1", "src-1", "2026-01-01T00:00:00Z")
        rows += motif_rows("o2", "root-2", "src-2", "2026-01-02T00:00:00Z")
        profile = audit_branch_evidence_persistence(rows)["profiles"][0]
        self.assertEqual(profile["independent_root_event_count"], 2)
        self.assertEqual(profile["independent_source_node_count"], 2)
        self.assertEqual(profile["interpretation"], "INDEPENDENT_ROOTS_MULTIPLE_SOURCES")

    def test_topology_variant_remains_separate_profile(self):
        rows = motif_rows("o1", "root-1", "src-1", "2026-01-01T00:00:00Z")
        variant = motif_rows("o2", "root-2", "src-2", "2026-01-02T00:00:00Z")
        variant[2]["start"], variant[2]["end"] = 5, 9
        rows += variant
        result = audit_branch_evidence_persistence(rows)
        self.assertEqual(result["structural_profile_count"], 2)

    def test_missing_parent_is_unresolved_not_independent(self):
        rows = motif_rows("o1", "derived-1", "src-copy", "2026-01-01T00:00:00Z",
                          parent="missing-root")
        profile = audit_branch_evidence_persistence(rows)["profiles"][0]
        self.assertEqual(profile["independent_root_event_count"], 0)
        self.assertEqual(profile["interpretation"], "LINEAGE_PARTIALLY_OR_FULLY_UNRESOLVED")

    def test_input_order_invariance_and_provenance(self):
        rows = motif_rows("o1", "root-1", "src-1", "2026-01-01T00:00:00Z")
        rows += motif_rows("o2", "root-2", "src-2", "2026-01-02T00:00:00Z")
        first = audit_branch_evidence_persistence(rows)
        second = audit_branch_evidence_persistence(list(reversed(rows)))
        self.assertEqual(first, second)
        self.assertTrue(first["invariants"]["all_occurrence_provenance_preserved"])


if __name__ == "__main__":
    unittest.main()
