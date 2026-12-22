import unittest
from experiments.segmentation11_branch_context_temporal_evolution import audit_branch_context_temporal_evolution


def triad(obs, event, source, timestamp, context="chat", parent=None):
    rows = []
    for suffix, cid, surface, start, end in (
        ("a", "A", "云舟海港", 0, 4),
        ("b", "B", "海港山川", 2, 6),
        ("c", "C", "山川湖泊", 4, 8),
    ):
        row = {
            "occurrence_id": obs + "-" + suffix, "candidate_id": cid,
            "surface": surface, "start": start, "end": end,
            "observation_id": obs, "event_id": event,
            "source_node_id": source, "timestamp": timestamp, "context": context,
        }
        if parent:
            row["derived_from_event_id"] = parent
        rows.append(row)
    return rows


class BranchContextTemporalEvolutionTests(unittest.TestCase):
    def fixture(self):
        rows = triad("o1", "root-1", "src-1", "2026-12-20T00:00:00Z")
        rows += triad("o2", "derived-1", "copy-1", "2026-12-21T00:00:00Z",
                      context="document", parent="root-1")
        rows += triad("o3", "root-2", "src-1", "2026-12-22T00:00:00Z",
                      context="document")
        rows += triad("o4", "root-3", "src-2", "2026-12-23T00:00:00Z",
                      context="meeting")
        return rows

    def test_separates_structure_context_and_evidence(self):
        result = audit_branch_context_temporal_evolution(self.fixture())
        self.assertEqual(result["structural_profile_count"], 1)
        p = result["profiles"][0]
        self.assertEqual(p["snapshot_count"], 4)
        self.assertEqual(p["cumulative_independent_root_event_count"], 3)
        self.assertEqual(p["cumulative_independent_source_node_count"], 2)
        self.assertEqual(p["transitions"][1]["evidence_status"], "ROOT_SUPPORT_REPLAY_ONLY")
        self.assertEqual(p["transitions"][1]["context_status"], "CONTEXT_SET_CHANGED")
        self.assertEqual(p["transitions"][2]["evidence_status"], "NEW_ROOTS_EXISTING_SOURCES")
        self.assertEqual(p["transitions"][3]["evidence_status"], "NEW_ROOTS_AND_NEW_SOURCES")

    def test_context_change_does_not_change_root_count(self):
        rows = triad("o1", "root-1", "src-1", "2026-12-20T00:00:00Z")
        rows += triad("o2", "derived-1", "copy-1", "2026-12-21T00:00:00Z",
                      context="document", parent="root-1")
        p = audit_branch_context_temporal_evolution(rows)["profiles"][0]
        self.assertEqual(p["cumulative_independent_root_event_count"], 1)
        self.assertEqual(p["snapshots"][1]["new_root_event_ids"], [])

    def test_input_order_invariance(self):
        rows = self.fixture()
        self.assertEqual(audit_branch_context_temporal_evolution(rows),
                         audit_branch_context_temporal_evolution(rows[::-1]))

    def test_all_motif_instances_retained(self):
        result = audit_branch_context_temporal_evolution(self.fixture())
        self.assertEqual(result["total_motif_instance_count"], 4)
        self.assertTrue(result["invariants"]["all_motif_instances_retained"])

    def test_missing_timestamp_rejected(self):
        rows = self.fixture()
        del rows[0]["timestamp"]
        with self.assertRaises(ValueError):
            audit_branch_context_temporal_evolution(rows)


if __name__ == "__main__":
    unittest.main()
