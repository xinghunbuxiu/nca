import unittest

from experiments.segmentation11_overlap_triad_evolution import audit_overlap_triad_evolution


def row(oid, cid, surface, start, end, obs, context, timestamp):
    return {
        "occurrence_id": oid, "candidate_id": cid, "surface": surface,
        "start": start, "end": end, "observation_id": obs,
        "event_id": "evt-" + oid, "source_node_id": "node-" + oid,
        "timestamp": timestamp, "context": context,
    }


class OverlapTriadEvolutionTests(unittest.TestCase):
    def fixture(self):
        return [
            row("a1", "A", "云舟海", 0, 3, "o1", "chat", "2026-12-01T00:00:00Z"),
            row("b1", "B", "舟海港", 2, 5, "o1", "chat", "2026-12-01T00:00:00Z"),
            row("c1", "C", "海港湾", 4, 7, "o1", "chat", "2026-12-01T00:00:00Z"),
            row("a2", "A", "云舟海", 0, 3, "o2", "document", "2026-12-02T00:00:00Z"),
            row("b2", "B", "舟海港", 1, 4, "o2", "document", "2026-12-02T00:00:00Z"),
            row("c2", "C", "海港湾", 2, 5, "o2", "document", "2026-12-02T00:00:00Z"),
            row("a3", "A", "云舟海", 0, 3, "o3", "meeting", "2026-12-03T00:00:00Z"),
            row("b3", "B", "舟海港", 2, 5, "o3", "meeting", "2026-12-03T00:00:00Z"),
            row("c3", "C", "海港湾", 4, 7, "o3", "meeting", "2026-12-03T00:00:00Z"),
        ]

    def test_chain_triangle_chain_evolution(self):
        result = audit_overlap_triad_evolution(self.fixture())
        self.assertEqual(result["snapshot_count"], 3)
        self.assertEqual(result["motif_signature_count"], 2)
        statuses = {
            motif["motif_signature"]["motif_type"]:
            [transition["status"] for transition in motif["transitions"]]
            for motif in result["motifs"]
        }
        self.assertEqual(statuses["CONNECTED_CHAIN"],
                         ["FIRST_OBSERVED", "REOBSERVED_AFTER_GAP"])
        self.assertEqual(statuses["TRIANGLE"], ["FIRST_OBSERVED"])

    def test_timestamp_order_is_input_order_invariant(self):
        rows = self.fixture()
        self.assertEqual(audit_overlap_triad_evolution(rows),
                         audit_overlap_triad_evolution(rows[::-1]))

    def test_missing_snapshot_is_not_deletion(self):
        result = audit_overlap_triad_evolution(self.fixture())
        self.assertIn("NOT_OBSERVED_IN_SNAPSHOT_IS_NOT_EVIDENCE_OF_STRUCTURAL_DISAPPEARANCE",
                      result["absence_semantics"])

    def test_all_observed_instances_and_provenance_are_retained(self):
        result = audit_overlap_triad_evolution(self.fixture())
        self.assertEqual(sum(x["triad_count"] for x in result["timeline"]), 3)
        self.assertEqual(sum(len(x["occurrence_provenance"]) for x in result["motifs"]), 3)
        self.assertTrue(result["invariants"]["all_observed_motif_instances_retained"])

    def test_missing_timestamp_is_rejected(self):
        rows = self.fixture()
        del rows[0]["timestamp"]
        with self.assertRaises(ValueError):
            audit_overlap_triad_evolution(rows)


if __name__ == "__main__":
    unittest.main()
